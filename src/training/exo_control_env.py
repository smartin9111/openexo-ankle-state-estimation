"""Gymnasium environment for training the C3 (PPO) exoskeleton controller.

The agent sees exactly what any controller sees (a PerceptionState turned into the 12-number
observation of src/controllers/ppo_features.py) and commands the two exo actuators. The reward
uses privileged simulator quantities (human effort, falls) which the agent never observes:

    r = alive_bonus - effort_term  -  exo_penalty * mean(|cmd| / peak)  -  smooth_penalty * mean(|cmd - previous cmd| / peak)
        [ - fall_penalty on a fall ]

The effort term depends on `reward`:
    total          human_effort / effort_scale
    plantarflexor  plantarflexor_effort / plantarflexor_scale
    mix            pf_weight * plantarflexor term + (1 - pf_weight) * total term     (default)
Both efforts are sums of squared muscle activations of the frozen human at this step, each divided by
its own exo-off mean so that both terms are about 1 per step without help. The alive bonus (1.0 in
train_c3.py) cancels that, so walking without help is worth about 0 per step. Without it every step
costs about -1 and a fall (-fall_penalty, which also ends the episode) would be cheaper than walking on:
the agent learns to fall. Sensor
noise / dropout / delay are re-drawn every episode from `conditions` (domain randomisation), so the
policy can be trained on top of any perception module (or the oracle).
"""
import gymnasium as gym
import numpy as np
from gymnasium import spaces

from src.controllers.ppo_features import OBS_DIM, PPOObservationBuilder, action_to_command

REWARDS = ("total", "plantarflexor", "mix")
BASE_SENSORS = dict(encoder_std=0.03, force_noise_std=0.0, dropout_probability=0.0,
                    dropout_burst_steps=1, delay_steps=0)


class ExoControlEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, env_factory, perception_factory, peak, conditions, episode_steps=300,
                 effort_scale=10.0, exo_penalty=0.05, fall_penalty=5.0, seed_base=10_000,
                 reward="mix", plantarflexor_scale=None, pf_weight=0.5, smooth_penalty=0.0,
                 alive_bonus=0.0, ekf_tuned=False):
        super().__init__()
        if reward not in REWARDS:
            raise ValueError(f"reward must be one of {REWARDS}, got {reward!r}")
        self.env = env_factory()
        self.dt = self.env.control_dt
        self.perception = perception_factory(self.env)
        self.builder = PPOObservationBuilder(dt=self.dt, peak=peak)
        self.peak = float(peak)
        self.conditions = dict(conditions)
        self.episode_steps = int(episode_steps)
        self.effort_scale = float(effort_scale)
        self.exo_penalty = float(exo_penalty)
        self.fall_penalty = float(fall_penalty)
        self.seed_base = int(seed_base)
        self.reward_mode = reward
        self.plantarflexor_scale = float(plantarflexor_scale if plantarflexor_scale else effort_scale)
        self.pf_weight = float(pf_weight)
        self.smooth_penalty = float(smooth_penalty)
        self.alive_bonus = float(alive_bonus)
        # P1 only: set the EKF measurement std to the true encoder noise of the episode's condition
        # (a filter tuned per condition instead of one fixed value)
        self.ekf_tuned = bool(ekf_tuned)
        self._previous_command = np.zeros(2)
        self._episode = 0
        self._rng = np.random.default_rng(self.seed_base)
        self.observation_space = spaces.Box(-3.0, 3.0, shape=(OBS_DIM,), dtype=np.float32)
        self.action_space = spaces.Box(-1.0, 1.0, shape=(2,), dtype=np.float32)
        self.condition = None
        self._steps = 0

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        episode_seed = int(seed) if seed is not None else self.seed_base + self._episode
        self._episode += 1
        names = sorted(self.conditions)
        forced = (options or {}).get("condition")
        self.condition = forced or names[int(self._rng.integers(len(names)))]
        self.env.configure_sensors(**{**BASE_SENSORS, **self.conditions[self.condition]})
        observation = self.env.reset(seed=episode_seed)
        sensors = {**BASE_SENSORS, **self.conditions[self.condition]}
        if self.ekf_tuned and hasattr(self.perception, "measurement_std"):
            self.perception.measurement_std = float(sensors["encoder_std"])
        if getattr(self.perception, "condition_tuned", False):  # P1 v2: always matched to the condition's sensors
            self.perception.measurement_std = float(sensors["encoder_std"])
            self.perception.force_noise_std = float(sensors["force_noise_std"])
        self.perception.reset()
        self.builder.reset()
        self._steps = 0
        self._previous_command = np.zeros(2)
        return self.builder.build(self.perception.process(observation)), {"condition": self.condition}

    def step(self, action):
        command = action_to_command(action, self.peak)
        self.builder.remember(command)
        observation, done = self.env.step(command)
        truth = self.env.ground_truth_for_logging_only()
        effort = float(truth["human_effort"])
        pf_effort = float(truth.get("plantarflexor_effort", float("nan")))
        total_term = effort / self.effort_scale
        pf_term = pf_effort / self.plantarflexor_scale if np.isfinite(pf_effort) else total_term
        if self.reward_mode == "total":
            effort_term = total_term
        elif self.reward_mode == "plantarflexor":
            effort_term = pf_term
        else:
            effort_term = self.pf_weight * pf_term + (1.0 - self.pf_weight) * total_term
        command = np.asarray(command, dtype=float)
        reward = (self.alive_bonus - effort_term - self.exo_penalty * float(np.mean(np.abs(command))) / self.peak
                  - self.smooth_penalty * float(np.mean(np.abs(command - self._previous_command))) / self.peak)
        self._previous_command = command
        self._steps += 1
        terminated = bool(done)  # the only way the real env ends is a fall
        if terminated:
            reward -= self.fall_penalty
        truncated = (not terminated) and self._steps >= self.episode_steps
        features = self.builder.build(self.perception.process(observation))
        return features, float(reward), terminated, truncated, {"effort": effort, "plantarflexor_effort": pf_effort, "condition": self.condition}

    def close(self):
        self.env.close()
