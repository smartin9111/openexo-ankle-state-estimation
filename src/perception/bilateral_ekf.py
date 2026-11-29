"""First P1 perception: two independent ankle EKFs behind ONE interface.

This module knows nothing about MyoAssist, PPO, or the exoskeleton controller.
"""
import numpy as np

from src.common.sensors import SIDES, SensorObservation
from src.common.types import PerceptionState
from src.perception.base import BasePerception
from src.perception.ekf import AnkleEKFPerception


class BilateralEKFPerception(BasePerception):
    def __init__(self, dt: float, measurement_std: float = 0.03,
                 contact_threshold: float = 10.0):
        self.dt = float(dt)
        self.measurement_std = float(measurement_std)
        self.contact_threshold = float(contact_threshold)
        self.reset()

    def reset(self):
        self.filters = {
            side: AnkleEKFPerception(
                dt=self.dt,
                measurement_noise=self.measurement_std**2,
                accel_noise=100.0,
            )
            for side in SIDES
        }

    def process(self, observation: SensorObservation) -> PerceptionState:
        angles, velocities = [], []
        contact = np.isfinite(observation.foot_force) & (
            observation.foot_force >= self.contact_threshold
        )
        for i, side in enumerate(SIDES):
            # The previous actuator command is known to the robot. It is used
            # only as an effective process-model input (not ground-truth torque).
            s = self.filters[side].process({
                "ankle_angle_measurement": observation.ankle_angle[i],
                "ankle_torque": observation.previous_exo_command[i],
            })
            angles.append(float(s.joint_positions[0]))
            velocities.append(float(s.joint_velocities[0]))

        return PerceptionState(
            joint_positions=np.asarray(angles, dtype=float),
            joint_velocities=np.asarray(velocities, dtype=float),
            muscle_activations=None,
            foot_contacts=contact,
            gait_phase=tuple("stance" if c else "swing" for c in contact),
        )


class ImprovedBilateralEKFPerception(BilateralEKFPerception):
    """P1 v2: the strongest classical baseline we could build without changing the estimator family.

    The same two ankle EKFs as P1, with three changes that give it the information the learned estimators already have:
      1. Latency compensation. Every observation is time-stamped, so the lag `time - sample_time` is known (the TCN
         reads it as an input feature). The filter state describes the moment of the sample; the output angle is
         extrapolated to now with the estimated velocity.
      2. Measurement noise matched to the condition (`measurement_std`, set by the environment/runner like the tuned P1).
      3. Stance label from a noise-aware threshold with hysteresis: on at max(contact_threshold, on_sigma * force noise),
         off at max(contact_threshold / 2, off_sigma * force noise); the label holds its value when the force is missing.
         The label itself is not predicted forward in time, so it still lags by the sensor latency.
    `force_noise_std` is the force-sensor noise of the condition (a sensor specification), set the same way as
    `measurement_std`. Nothing here reads ground truth.
    """

    condition_tuned = True  # the environment/runner set measurement_std and force_noise_std per condition

    def __init__(self, dt: float, measurement_std: float = 0.03, force_noise_std: float = 0.0,
                 contact_threshold: float = 10.0, on_sigma: float = 3.0, off_sigma: float = 1.5,
                 max_lag: float = 0.5):
        self.force_noise_std = float(force_noise_std)
        self.on_sigma = float(on_sigma)
        self.off_sigma = float(off_sigma)
        self.max_lag = float(max_lag)
        super().__init__(dt=dt, measurement_std=measurement_std, contact_threshold=contact_threshold)

    def reset(self):
        super().reset()
        self._contact = np.zeros(len(SIDES), dtype=bool)

    def _thresholds(self):
        sigma = self.force_noise_std
        on = max(self.contact_threshold, self.on_sigma * sigma)
        off = max(0.5 * self.contact_threshold, self.off_sigma * sigma)
        return on, min(off, on)

    def process(self, observation: SensorObservation) -> PerceptionState:
        lag = float(np.clip(observation.time - observation.sample_time, 0.0, self.max_lag))
        on, off = self._thresholds()
        angles, velocities = [], []
        for i, side in enumerate(SIDES):
            s = self.filters[side].process({
                "ankle_angle_measurement": observation.ankle_angle[i],
                "ankle_torque": observation.previous_exo_command[i],
            })
            theta, omega = float(s.joint_positions[0]), float(s.joint_velocities[0])
            angles.append(theta + omega * lag)
            velocities.append(omega)
            force = observation.foot_force[i]
            if np.isfinite(force):
                self._contact[i] = (force >= off) if self._contact[i] else (force >= on)
        contact = self._contact.copy()
        return PerceptionState(
            joint_positions=np.asarray(angles, dtype=float),
            joint_velocities=np.asarray(velocities, dtype=float),
            muscle_activations=None,
            foot_contacts=contact,
            gait_phase=tuple("stance" if c else "swing" for c in contact),
        )
