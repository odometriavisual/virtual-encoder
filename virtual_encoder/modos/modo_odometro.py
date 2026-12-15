import threading
import numpy as np

from visual_odometer import VisualOdometer

from virtual_encoder.estados import (
    EstadoAquisicaoOdometro,
    EstadoErro,
    EstadoReadyOdometro,
)
from virtual_encoder.dsp import to_grayscale
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from virtual_encoder.virtual_encoder import VirtualEncoder


class ModoOdometro:
    def __init__(self, ve: "VirtualEncoder"):
        self.ve = ve

        self.ve.set("modo", "Odometro")

        self.estado = EstadoReadyOdometro(self.ve)

        img = to_grayscale(self.ve.camera.get_img())
        self.odometer = VisualOdometer(
            img.shape, frequency_window_params={"factor": 0.1}, async_mode=True
        )

        # Fill odometer buffers
        self.odometer.feed_image(img)
        self.odometer.feed_image(img)

        # Odometer syncronization
        self.new_image_event = threading.Event()
        self.is_running = True

        self.pending_displacement = np.zeros(2)
        self.acc = np.zeros(2)

        def _preprocess_last_img():
            while self.is_running:
                self.odometer.feed_image(to_grayscale(self.ve.camera.get_img()))
                self.new_image_event.set()

        def _estimate_distance():
            self.new_image_event.clear()

            while self.is_running:
                self.new_image_event.wait()
                self.new_image_event.clear()

                try:
                    disp = self.odometer.get_displacement()

                    if len(disp) < 3 or disp[2] < 10:
                        new_displacement = np.array([-disp[0], disp[1]])
                    else:
                        new_displacement = np.array([0, 0], np.float64)

                except ValueError as e:
                    new_displacement = np.array([0, 0], np.float64)

                if np.linalg.norm(new_displacement) >= self.ve.config.dead_zone:
                    self.pending_displacement += new_displacement
                    self.acc += new_displacement

                self.ve.set(
                    "pos",
                    {
                        "x": self.acc[0],
                        "y": self.acc[1],
                        "sr": self.ve.spatial_resolution,
                        "dx": new_displacement[0],
                        "dy": new_displacement[1],
                    },
                )

        self.preprocess_thread = threading.Thread(
            target=_preprocess_last_img, daemon=True
        ).start()
        self.estimate_thread = threading.Thread(
            target=_estimate_distance, daemon=True
        ).start()

    def stop(self):
        self.is_running = False
        self.estado.stop()

    def run(self):
        match self.estado:
            case EstadoReadyOdometro() | EstadoAquisicaoOdometro():
                self.pending_displacement = self.estado.run(self.pending_displacement)
            case _:
                self.estado.run()

    def handle_event(self, ev):
        match self.estado, ev:
            case _, "reset_position":
                self.acc = np.zeros(2)

            case _, ("Erro", message):
                self.estado = EstadoErro(self.ve, message)

            case EstadoReadyOdometro(), "reset_modo_odometro":
                self.estado = EstadoReadyOdometro(self.ve)

            case EstadoErro(), "return_from_error":
                self.estado = EstadoReadyOdometro(self.ve)

            case EstadoReadyOdometro(), (
                "start_acquisition",
                _,
                reason,
            ):  # ESTADO, PULSOS P/ SEG, REASON
                self.estado = EstadoAquisicaoOdometro(self.ve, reason)
                self.pending_displacement = np.zeros(2)
                self.acc = np.zeros(2)

            case EstadoAquisicaoOdometro(), "stop_acquisition":
                self.estado.stop()
                self.estado = EstadoReadyOdometro(self.ve)
