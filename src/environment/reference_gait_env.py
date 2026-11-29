"""PROXY environment: open-loop replay of MyoAssist's reference walking kinematics.

Why it exists: it needs NO trained walking policy, so the whole
perception -> controller -> evaluation -> video chain can be exercised anywhere.
What it is NOT: a simulation of the exoskeleton's effect on the human. The
human is replayed kinematically and ignores the exo, so system-level metrics
(human effort, falls) are NaN/False here and results from this environment must
never be reported as findings about assistance. It is valid for perception
quality (angle/velocity/stance error under noise, delay and dropout) and for the
perception -> controller command deviation.

Foot force is synthetic (a half-sine over each stance phase scaled to body
weight); stance itself is derived from the foot heights of the replayed pose.

Same interface as FrozenHumanWalkingEnv.
"""
from pathlib import Path

import numpy as np

from src.environment.sensor_model import SensorCorruptor, SensorNoiseConfig

REFERENCE_DEFAULT = "rl_train/reference_data/short_reference_gait.npz"
BODY_WEIGHT_N = 900.0
STANCE_SPEED_MPS = 0.9   # foot world speed below which the foot counts as planted
STANCE_HEIGHT_M = 0.06   # ... and within this height of the lowest point


class ReferenceGaitEnv:
    is_physical = False  # open-loop replay: the exo cannot affect the human

    def __init__(self, reference_npz=REFERENCE_DEFAULT, seed=0, control_framerate=30,
                 episode_steps=900, segment=(0.0, 1.0), **noise):
        from scipy.signal import butter, filtfilt

        from src.environment.openexo_env import OpenExoEnvironment

        self.control_dt = 1.0 / control_framerate
        self.episode_steps = int(episode_steps)
        self.segment = (float(segment[0]), float(segment[1]))  # part of the trial episodes start in
        self.seed = int(seed)
        self.noise = SensorNoiseConfig(**noise)
        self.corruptor = SensorCorruptor(self.noise, seed=self.seed)
        self._renderer = None

        # Only used for the model (forward kinematics + rendering), never stepped.
        self._exo = OpenExoEnvironment()
        self.sim_model, self.sim_data = self._exo.model, self._exo.data
        import mujoco as mj
        self._mj = mj
        names = {mj.mj_id2name(self.sim_model, mj.mjtObj.mjOBJ_JOINT, i): i
                 for i in range(self.sim_model.njnt)}

        ref = np.load(Path(reference_npz).expanduser(), allow_pickle=True)["series_data"].item()
        fs = float(np.load(Path(reference_npz).expanduser(), allow_pickle=True)["metadata"].item()["sample_rate"])
        b, a = butter(4, 8.0 / (fs / 2.0))
        n = len(ref["q_ankle_angle_r"])
        t_ref = np.arange(n) / fs
        t_grid = np.arange(0.0, t_ref[-1], self.control_dt)
        self.t_grid = t_grid
        self.joints = [k[2:] for k in ref if k.startswith("q_") and k[2:] in names]
        self.q = {j: np.interp(t_grid, t_ref, filtfilt(b, a, np.asarray(ref["q_" + j], float)))
                  for j in self.joints}
        self.dq = {j: np.interp(t_grid, t_ref, filtfilt(b, a, np.asarray(ref["dq_" + j], float)))
                  for j in ("ankle_angle_r", "ankle_angle_l")}
        self._jnt_qadr = {j: int(self.sim_model.jnt_qposadr[names[j]]) for j in self.joints}
        self._precompute_stance()
        self.k0 = 0
        self.k = 0
        self._last_ctrl = np.zeros(2)

    # ------------------------------------------------------------- kinematics
    def _set_pose(self, k):
        d, m = self.sim_data, self.sim_model
        for j in self.joints:
            d.qpos[self._jnt_qadr[j]] = self.q[j][k]
        mj = self._mj
        for e in range(m.neq):  # coupled joints (knee translations) follow polynomial constraints
            if m.eq_type[e] == mj.mjtEq.mjEQ_JOINT:
                dep, ind = int(m.eq_obj1id[e]), int(m.eq_obj2id[e])
                x = d.qpos[m.jnt_qposadr[ind]] if ind >= 0 else 0.0
                d.qpos[m.jnt_qposadr[dep]] = np.polyval(m.eq_data[e, :5][::-1], x)
        mj.mj_forward(m, d)

    def _precompute_stance(self):
        """Stance = foot (heel/toe mean) nearly stationary in the world and close to the ground.

        Gives regular strides (about 1.13 s), ~59 % stance, ~17 % double support, no flight
        phase for the MyoAssist reference trial. Absolute foot height alone is unreliable
        because the replayed model is not fitted to the subject.
        """
        mj, m, d = self._mj, self.sim_model, self.sim_data
        ids = {s: [mj.mj_name2id(m, mj.mjtObj.mjOBJ_BODY, f"{b}_{s}") for b in ("calcn", "toes")]
               for s in ("r", "l")}
        K = len(self.t_grid)
        x = {s: np.zeros((K, 2)) for s in ids}
        z = {s: np.zeros((K, 2)) for s in ids}
        for k in range(K):
            self._set_pose(k)
            for s in ids:
                for j, i in enumerate(ids[s]):
                    x[s][k, j], z[s][k, j] = d.xpos[i][0], d.xpos[i][2]
        stance = []
        for s in ("r", "l"):
            speed = np.abs(np.gradient(x[s], self.control_dt, axis=0)).mean(axis=1)
            stance.append((speed < STANCE_SPEED_MPS) & (z[s].min(axis=1) < STANCE_HEIGHT_M))
        self.stance = np.stack(stance, axis=1)  # (K, 2)
        # synthetic force: half-sine over each contiguous stance phase
        force = np.zeros(self.stance.shape)
        for i in range(2):
            s = self.stance[:, i].astype(int)
            edges = np.flatnonzero(np.diff(np.r_[0, s, 0]))
            for a, b in zip(edges[::2], edges[1::2]):
                u = (np.arange(a, b) - a + 0.5) / (b - a)
                force[a:b, i] = BODY_WEIGHT_N * np.sin(np.pi * u) ** 0.5
        self.force = force

    # -------------------------------------------------------------- interface
    def configure_sensors(self, **changes):
        self.noise = self.noise.updated(**changes)
        self.corruptor.config = self.noise

    def reset(self, seed=None):
        if seed is not None:
            self.seed = int(seed)
        rng = np.random.default_rng(self.seed)
        K = len(self.t_grid)
        lo, hi = int(self.segment[0] * K), int(self.segment[1] * K)
        latest = hi - self.episode_steps - 2
        if latest <= lo:
            raise ValueError(
                f"segment {self.segment} of the reference trial ({hi - lo} steps) is shorter than "
                f"an episode ({self.episode_steps} steps)")
        self.k0 = int(rng.integers(lo, latest))
        self.k = self.k0
        self._last_ctrl = np.zeros(2)
        self.corruptor.reset(self.seed + 10_000)
        self._set_pose(self.k)
        return self._observe()

    def _truth_angle(self):
        return np.array([self.q["ankle_angle_r"][self.k], self.q["ankle_angle_l"][self.k]])

    def _observe(self):
        return self.corruptor.corrupt(
            (self.k - self.k0) * self.control_dt, self._truth_angle(), self.force[self.k],
            self._last_ctrl.copy())

    def step(self, desired_exo_ctrl):
        ctrl = np.asarray(desired_exo_ctrl, dtype=float)
        if ctrl.shape != (2,) or not np.all(np.isfinite(ctrl)):
            raise ValueError("Expected finite exo commands [right, left]")
        self._last_ctrl = np.clip(ctrl, -0.5, 0.0)
        self.k += 1
        done = (self.k - self.k0) >= self.episode_steps or self.k >= len(self.t_grid) - 1
        self._set_pose(self.k)
        return self._observe(), bool(done)

    def ground_truth_for_logging_only(self):
        return {
            "true_angle": self._truth_angle(),
            "true_velocity": np.array([self.dq["ankle_angle_r"][self.k], self.dq["ankle_angle_l"][self.k]]),
            "true_foot_force": self.force[self.k].copy(),
            "pelvis_height": float(self.q["pelvis_ty"][self.k]),
            "pelvis_x": float(self.q["pelvis_tx"][self.k]),
            "human_effort": float("nan"),          # not simulated in the proxy
            "plantarflexor_effort": float("nan"),  # not simulated in the proxy
        }

    def render_frame(self, width=640, height=480):
        mj = self._mj
        if self._renderer is None or self._renderer.width != width or self._renderer.height != height:
            self._renderer = mj.Renderer(self.sim_model, height, width)
        cam = mj.MjvCamera()
        cam.type = mj.mjtCamera.mjCAMERA_FREE
        pelvis = self.sim_data.body("pelvis").xpos
        cam.lookat[:] = [pelvis[0], pelvis[1], 0.85]
        cam.distance, cam.azimuth, cam.elevation = 2.3, 90.0, -6.0
        self._renderer.update_scene(self.sim_data, camera=cam)
        return self._renderer.render()

    def close(self):
        if self._renderer is not None:
            self._renderer.close()
            self._renderer = None
