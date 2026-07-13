from __future__ import annotations

from PySide6.QtCore import QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtCore import Qt

from utils.helpers import format_seconds


class VideoPlayerWidget(QWidget):
    """
    Reproductor de video que carga el archivo directamente desde su
    ruta absoluta original. Nunca copia ni mueve el archivo.

    Soporta MP4 / MKV / AVI / WebM (según los códecs disponibles en el
    backend multimedia de Qt en el sistema del usuario), recuerda la
    posición de reproducción, control de velocidad y pantalla completa.
    """

    position_changed_seconds = Signal(float)
    playback_finished = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._duration_ms = 0
        self._build_ui()
        self._wire_player()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumHeight(360)
        layout.addWidget(self.video_widget, 1)

        controls = QHBoxLayout()

        self.play_button = QPushButton("▶")
        self.play_button.setObjectName("IconButton")
        self.play_button.setFixedSize(34, 34)
        controls.addWidget(self.play_button)

        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setObjectName("CardSubtitle")
        controls.addWidget(self.time_label)

        self.seek_slider = QSlider(Qt.Horizontal)
        self.seek_slider.setRange(0, 0)
        controls.addWidget(self.seek_slider, 1)

        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["0.5x", "0.75x", "1x", "1.25x", "1.5x", "2x"])
        self.speed_combo.setCurrentText("1x")
        controls.addWidget(self.speed_combo)

        self.fullscreen_button = QPushButton("⛶")
        self.fullscreen_button.setObjectName("IconButton")
        self.fullscreen_button.setFixedSize(34, 34)
        controls.addWidget(self.fullscreen_button)

        layout.addLayout(controls)

    def _wire_player(self) -> None:
        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
        self.player.setVideoOutput(self.video_widget)

        self.play_button.clicked.connect(self._toggle_play)
        self.seek_slider.sliderMoved.connect(self._on_seek)
        self.speed_combo.currentTextChanged.connect(self._on_speed_changed)
        self.fullscreen_button.clicked.connect(self._toggle_fullscreen)

        self.player.durationChanged.connect(self._on_duration_changed)
        self.player.positionChanged.connect(self._on_position_changed)
        self.player.playbackStateChanged.connect(self._on_state_changed)
        self.player.mediaStatusChanged.connect(self._on_media_status_changed)

    # --- API pública ---

    def load(self, path: str, start_position_seconds: float = 0.0) -> None:
        self.player.setSource(QUrl.fromLocalFile(path))
        if start_position_seconds > 0:
            self.player.setPosition(int(start_position_seconds * 1000))
        self.player.play()

    def current_position_seconds(self) -> float:
        return self.player.position() / 1000

    def pause(self) -> None:
        self.player.pause()

    # --- Slots internos ---

    def _toggle_play(self) -> None:
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def _on_state_changed(self, state) -> None:
        self.play_button.setText("⏸" if state == QMediaPlayer.PlayingState else "▶")

    def _on_seek(self, value: int) -> None:
        self.player.setPosition(value)

    def _on_speed_changed(self, text: str) -> None:
        rate = float(text.replace("x", ""))
        self.player.setPlaybackRate(rate)

    def _on_duration_changed(self, duration_ms: int) -> None:
        self._duration_ms = duration_ms
        self.seek_slider.setRange(0, duration_ms)
        self._refresh_time_label()

    def _on_position_changed(self, position_ms: int) -> None:
        if not self.seek_slider.isSliderDown():
            self.seek_slider.setValue(position_ms)
        self._refresh_time_label()
        self.position_changed_seconds.emit(position_ms / 1000)

    def _on_media_status_changed(self, status) -> None:
        if status == QMediaPlayer.EndOfMedia:
            self.playback_finished.emit()

    def _refresh_time_label(self) -> None:
        current = format_seconds(self.player.position() / 1000)
        total = format_seconds(self._duration_ms / 1000)
        self.time_label.setText(f"{current} / {total}")

    def _toggle_fullscreen(self) -> None:
        if self.video_widget.isFullScreen():
            self.video_widget.setFullScreen(False)
        else:
            self.video_widget.setFullScreen(True)
