"""MyoAssist boundary: frozen human gait PPO + independently controlled exo.

This is the ONLY module in Milestone 1 that imports MyoAssist internals.
The human PPO supplies ONLY its 22 muscle actions; our controller overrides
both ankle-exoskeleton actions BEFORE every 30-Hz environment step.

Run from the MyoAssist repository directory because the original saved
session config contains paths relative to that repository.
"""
import contextlib
import glob
import json
import random
from pathlib import Path
import re

import numpy as np

from src.common.sensors import SensorObservation
from src.environment.action_adapter import ExoActionAdapter
from src.environment.sensor_model import SensorCorruptor, SensorNoiseConfig


@contextlib.contextmanager
def seeded_unseeded_rng(seed):
    """Make MyoAssist's reset reproducible without touching its source.

    MyoAssistLegImitation.reset() draws the initial reference index from an UNSEEDED
    `np.random.default_rng()` (a TODO in their code), so the same seed gave a different
    starting gait phase and cells of the matrix were not comparable. For the duration of the
    reset, calls without an explicit seed receive ours instead.
    """
    original = np.random.default_rng
    random.seed(seed)
    np.random.seed(seed % (2**32))
    np.random.default_rng = lambda *args, **kwargs: original(*(args or (seed,)), **kwargs)
    try:
        yield
    finally:
        np.random.default_rng = original


def newest_checkpoint(session_dir):
    candidates = []
    for item in glob.glob(str(Path(session_dir) / "trained_models" / "model_*")):
        match = re.search(r"model_(\d+)", Path(item).name)
        if match:
            candidates.append((int(match.group(1)), item))
    if not candidates:
        raise FileNotFoundError(f"Missing trained model in {session_dir}/trained_models")
    item = max(candidates)[1]
    return item[:-4] if item.endswith(".zip") else item


class FrozenHumanWalkingEnv:
    is_physical = True   # the human is simulated, the exo can change its gait / make it fall

    def __init__(self, session_dir, checkpoint=None, seed=42,
                 encoder_std=0.03, dropout_probability=0.0, dropout_burst_steps=1,
                 force_noise_std=0.0, delay_steps=0):
        # Imports deferred so perception/controller unit tests require ONLY numpy.
        from rl_train.envs.environment_handler import EnvironmentHandler
        from rl_train.envs.myoassist_leg_base import MyoAssistLegBase
        from rl_train.utils.data_types import DictionableDataclass

        self.seed = int(seed)
        self.noise = SensorNoiseConfig(
            encoder_std=float(encoder_std), dropout_probability=float(dropout_probability),
            dropout_burst_steps=int(dropout_burst_steps),
            force_noise_std=float(force_noise_std), delay_steps=int(delay_steps))
        self.corruptor = SensorCorruptor(self.noise, seed=self.seed)
        self._renderer = None
        self.env = None
        session_dir = Path(session_dir).expanduser().resolve()
        with (session_dir / "session_config.json").open() as f:
            config_dict = json.load(f)
        cfg_type = EnvironmentHandler.get_config_type_from_session_id(
            config_dict["env_params"]["env_id"]
        )
        config = DictionableDataclass.create(cfg_type, config_dict)
        config.env_params.num_envs = 1
        config.env_params.custom_max_episode_steps = 10**9
        config.env_params.out_of_trajectory_threshold = 10**6
        # Exactly the same composed-model override as the existing successful
        # test_frozen_human_custom_exo.py. The old config's XML is unavailable.
        config.env_params.model_path = None
        config.env_params.msk_key = "myolegs22"
        config.env_params.device_key = "OpenExo_L1"
        config.env_params.terrain = None

        self.env = EnvironmentHandler.create_environment(
            config, is_rendering_on=False, is_evaluate_mode=True
        )
        # MyoAssist's reset() only overwrites the joints covered by the reference motion; the rest
        # of the simulator state (other joints, velocities, accelerations) leaks over from the
        # previous episode. Remember the pristine state to restore it before every reset.
        self._clean_state = self._snapshot_state()

        self.model = EnvironmentHandler.get_stable_baselines3_model(
            config, self.env,
            trained_model_path=str(checkpoint or newest_checkpoint(session_dir)),
        )
        self.control_dt = 1.0 / config.env_params.control_framerate
        self.base = self.env.unwrapped
        if config.evaluate_param_list:
            ev = config.evaluate_param_list[0]
            v_min = ev.get("min_target_velocity", 1.25)
            v_max = ev.get("max_target_velocity", 1.25)
            self.base.set_target_velocity_mode_manually(
                MyoAssistLegBase.VelocityMode[ev.get("velocity_mode", "UNIFORM")],
                0, (v_min + v_max) / 2, v_min, v_max,
                target_velocity_period=ev.get("target_velocity_period", 2),
            )

        
        model = self.base.sim.model
        self.exo_ids = tuple(
            int(model.name2id(f"Exo_{s.upper()}", "actuator"))
            for s in ("r", "l")
        )
        print(f"Exoskeleton actuator IDs: {self.exo_ids}")

        if self.exo_ids != (22, 23):
            raise RuntimeError(
                f"Unexpected exoskeleton actuator indices {self.exo_ids}; "
                "saved PPO assumes human actions 0:22, exo actions 22:24"
            )
        # plantarflexor muscle actuators (muscle activation d.act is indexed like ctrl)
        names = [model.id2name(i, "actuator") for i in range(model.nu)]
        self._muscle_count = ExoActionAdapter.PPO_MUSCLE_COUNT
        self._plantarflexor_idx = [
            i for i, n in enumerate(names[:self._muscle_count])
            if n.split("_")[0] in ("gastroc", "soleus")
        ]
        from src.common.muscles import MUSCLE_NAMES
        if tuple(names[:self._muscle_count]) != MUSCLE_NAMES:
            raise RuntimeError(f"Unexpected muscle order {names[:self._muscle_count]}; "
                               "update MUSCLE_NAMES in src/common/muscles.py")
        model_ids = tuple(int(model.joint(f"ankle_angle_{s}").dofadr[0]) for s in ("r", "l"))
        self._ankle_dofs = list(model_ids)
        self._last_ctrl = np.zeros(2)
        self._policy_obs = None

    # ------------------------------------------------------------ interface
    def configure_sensors(self, **changes):
        """Change noise/dropout/delay for the next episodes (cheap, no env rebuild)."""
        self.noise = self.noise.updated(**changes)
        self.corruptor.config = self.noise

    _STATE_FIELDS = ("qpos", "qvel", "act", "ctrl", "qacc_warmstart", "time")

    def _snapshot_state(self):
        data = self.env.unwrapped.sim.data
        return {k: np.array(getattr(data, k), dtype=float).copy() for k in self._STATE_FIELDS}

    def _restore_clean_state(self):
        data = self.base.sim.data
        for key, value in self._clean_state.items():
            target = getattr(data, key)
            if np.ndim(target) == 0:
                setattr(data, key, float(value))
            else:
                target[:] = value

    def reset(self, seed=None) -> SensorObservation:
        if seed is not None:
            self.seed = int(seed)
        self._restore_clean_state()
        with seeded_unseeded_rng(self.seed):
            try:
                self._policy_obs, _ = self.env.reset(seed=self.seed)
            except TypeError:  # wrapper without gymnasium-style seeding
                self._policy_obs, _ = self.env.reset()
        self._last_ctrl = np.zeros(2)
        self.corruptor.reset(self.seed)
        return self.read_sensors()

    def _true_signals(self):
        d = self.base.sim.data
        angle = np.array([float(d.joint(f"ankle_angle_{s}").qpos[0]) for s in ("r", "l")])
        force = np.array([
            float(d.sensor(f"{s}_foot").data[0] + d.sensor(f"{s}_toes").data[0])
            for s in ("r", "l")
        ])
        return angle, force

    def read_sensors(self) -> SensorObservation:
        angle, force = self._true_signals()
        return self.corruptor.corrupt(
            float(self.base.sim.data.time), angle, force, self._last_ctrl.copy())

    def step(self, desired_exo_ctrl):
        full_action, _ = self.model.predict(self._policy_obs, deterministic=True)
        action = ExoActionAdapter.replace_exo_actions(full_action, desired_exo_ctrl)
        self._policy_obs, _, terminated, truncated, _ = self.env.step(action)
        d = self.base.sim.data
        applied_ctrl = np.array([float(d.ctrl[i]) for i in self.exo_ids])
        ExoActionAdapter.assert_applied(desired_exo_ctrl, applied_ctrl)
        self._last_ctrl = applied_ctrl
        done = bool(np.asarray(terminated).any() or np.asarray(truncated).any())
        return self.read_sensors(), done

    def ground_truth_for_logging_only(self):
        """Never send this privileged state to a perception or controller!"""
        d = self.base.sim.data
        angle, force = self._true_signals()
        act = np.asarray(d.act, dtype=float)[:self._muscle_count]
        return {
            "true_angle": angle,
            "true_velocity": np.array([
                float(d.joint(f"ankle_angle_{side}").qvel[0])
                for side in ("r", "l")
            ]),
            "true_foot_force": force,
            "pelvis_height": float(d.body("pelvis").xpos[2]),
            "pelvis_x": float(d.body("pelvis").xpos[0]),
            # human effort: sum of squared muscle activations (all / plantarflexors)
            "human_effort": float(np.sum(act ** 2)),
            "plantarflexor_effort": float(np.sum(act[self._plantarflexor_idx] ** 2)),
            # mechanism (logging only): activations, exo torque [Nm, negative = plantarflexion] and the
            # torque the muscles deliver at each ankle (total actuator torque at the joint minus the exo)
            "muscle_activation": act.copy(),
            "exo_torque": np.asarray(d.actuator_force, dtype=float)[list(self.exo_ids)].copy(),
            "ankle_muscle_torque": (np.asarray(d.qfrc_actuator, dtype=float)[self._ankle_dofs]
                                    - np.asarray(d.actuator_force, dtype=float)[list(self.exo_ids)]),
        }

    def render_frame(self, width=640, height=480):
        """RGB frame from a side-view camera that follows the pelvis (needs MUJOCO_GL=egl|glfw)."""
        import mujoco as mj
        sim = self.base.sim
        if self._renderer is None or self._renderer.width != width or self._renderer.height != height:
            self._renderer = mj.Renderer(sim.model.ptr, height, width)
        cam = mj.MjvCamera()
        cam.type = mj.mjtCamera.mjCAMERA_FREE
        cam.lookat[:] = np.array(sim.data.body("pelvis").xpos, dtype=float) * [1, 1, 0] + [0, 0, 0.9]
        cam.distance, cam.azimuth, cam.elevation = 2.4, 90.0, -6.0
        self._renderer.update_scene(sim.data.ptr, camera=cam)
        return self._renderer.render()

    def close(self):
        if self._renderer is not None:
            self._renderer.close()
            self._renderer = None
        if self.env is not None:
            self.env.close()
