from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QEvent, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QPalette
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

from utils.helpers import format_seconds


class _FullScreenContainer(QWidget):
    """
    Contenedor top-level dedicado para el modo pantalla completa.

    Se usa en vez de `QVideoWidget.setFullScreen()` directamente porque,
    en algunos backends/plataformas, ese método deja el widget del
    video con su tamaño original mientras el resto de la pantalla se
    oscurece (el video nunca "crece"), y además no responde a Esc.
    Aquí controlamos manualmente el ciclo de vida: reparentamos el
    QVideoWidget dentro de esta ventana, la mostramos con
    `showFullScreen()`, y devolvemos el widget a su lugar original al
    salir (con Esc, doble clic, o el botón de salir).

    IMPORTANTE: el fondo negro se aplica con QPalette (no con
    `setStyleSheet`). Ponerle un stylesheet propio a este contenedor
    crea un nuevo "alcance" de hoja de estilos que puede opacar la
    hoja de estilos global de la app en sus hijos (botones, combos),
    dejando el texto de los controles invisible. Con QPalette el fondo
    se pinta igual, pero los controles siguen heredando el tema
    completo de la aplicación con normalidad.
    """

    escape_requested = Signal()

    def __init__(self, owner: "VideoPlayerWidget") -> None:
        super().__init__()
        self._owner = owner
        self.setWindowFlag(Qt.FramelessWindowHint, True)
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(QPalette.Window, QColor("black"))
        self.setPalette(palette)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.layout_ = layout

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key_Escape:
            self.escape_requested.emit()
            return
        if self._owner.handle_shortcut(event.key()):
            return
        super().keyPressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        self.escape_requested.emit()
        super().mouseDoubleClickEvent(event)


class VideoPlayerWidget(QWidget):
    """
    Reproductor de video que carga el archivo directamente desde su
    ruta absoluta original. Nunca copia ni mueve el archivo.

    Soporta MP4 / MKV / AVI / WebM (según los códecs disponibles en el
    backend multimedia de Qt en el sistema del usuario). No reproduce
    automáticamente al cargar: el usuario decide cuándo darle play.
    Recuerda la posición de reproducción, control de velocidad y
    pantalla completa real (con salida por Esc o doble clic).

    El progreso (barra, tiempo, ícono de play/pausa) se refresca por
    triplicado -- señales de QMediaPlayer, un temporizador de
    respaldo que sondea cada 250 ms, y una actualización inmediata al
    interactuar -- para que la UI nunca se quede "congelada" aunque
    alguna señal no llegue a tiempo en ciertos backends/plataformas.

    Atajos de teclado (con el reproductor enfocado, o siempre en
    pantalla completa):
      Espacio / K   Reproducir / pausar
      ← / J         Retroceder 10 segundos
      → / L         Adelantar 10 segundos
      ↑             Subir volumen
      ↓             Bajar volumen
      M             Silenciar / activar sonido
      F             Alternar pantalla completa
      Esc           Salir de pantalla completa
    """

    position_changed_seconds = Signal(float)
    playback_finished = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._duration_ms = 0
        self._fullscreen_container: Optional[_FullScreenContainer] = None
        self._is_fullscreen = False
        self._build_ui()
        self._wire_player()
        self.setFocusPolicy(Qt.StrongFocus)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumHeight(360)
        self.setToolTip(
            "Espacio: reproducir/pausar · ←/→: -10s/+10s · ↑/↓: volumen · M: silenciar · F: pantalla completa"
        )
        # Este layout es el "hogar" original del video; lo usamos para
        # devolver el widget a su sitio al salir de pantalla completa.
        self.video_container_layout = layout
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
        self.fullscreen_button.setToolTip("Pantalla completa (Esc para salir)")
        controls.addWidget(self.fullscreen_button)

        # Se envuelve en un QWidget porque reparentar un QWidget entre
        # layouts (removeWidget/addWidget) es una operación nativa y
        # segura en Qt; reparentar un QLayout directamente no lo es.
        self.controls_widget = QWidget()
        self.controls_widget.setLayout(controls)
        layout.addWidget(self.controls_widget)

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

        # Temporizador de respaldo: además de las señales de
        # QMediaPlayer (que en algunos backends se emiten con poca
        # frecuencia o de forma poco confiable), este temporizador
        # corre siempre mientras el widget exista y sincroniza tanto
        # la posición/barra de progreso como el ícono de play/pausa
        # directamente desde el estado real del reproductor.
        self._progress_timer = QTimer(self)
        self._progress_timer.setInterval(250)
        self._progress_timer.timeout.connect(self._poll_player_state)
        self._progress_timer.start()

    # --- API pública ---

    def load(self, path: str, start_position_seconds: float = 0.0) -> None:
        self.player.setSource(QUrl.fromLocalFile(path))
        if start_position_seconds > 0:
            self.player.setPosition(int(start_position_seconds * 1000))
        # Sin autoplay: se deja pausado hasta que el usuario le dé play.
        self._sync_play_button()

    def current_position_seconds(self) -> float:
        return self.player.position() / 1000

    def pause(self) -> None:
        self.player.pause()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if self.handle_shortcut(event.key()):
            return
        super().keyPressEvent(event)

    def handle_shortcut(self, key: int) -> bool:
        """Ejecuta el atajo correspondiente a `key`. Devuelve True si lo manejó."""
        if key in (Qt.Key_Space, Qt.Key_K):
            self._toggle_play()
        elif key in (Qt.Key_Left, Qt.Key_J):
            self._seek_relative(-10_000)
        elif key in (Qt.Key_Right, Qt.Key_L):
            self._seek_relative(10_000)
        elif key == Qt.Key_Up:
            self._adjust_volume(0.1)
        elif key == Qt.Key_Down:
            self._adjust_volume(-0.1)
        elif key == Qt.Key_M:
            self._toggle_mute()
        elif key == Qt.Key_F:
            self._toggle_fullscreen()
        else:
            return False
        return True

    def _seek_relative(self, delta_ms: int) -> None:
        new_position = max(0, min(self.player.position() + delta_ms, self._duration_ms))
        self.player.setPosition(new_position)
        self._apply_position(new_position)

    def _adjust_volume(self, delta: float) -> None:
        new_volume = max(0.0, min(self.audio_output.volume() + delta, 1.0))
        self.audio_output.setVolume(new_volume)

    def _toggle_mute(self) -> None:
        self.audio_output.setMuted(not self.audio_output.isMuted())

    # --- Slots internos ---

    def _toggle_play(self) -> None:
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            self.player.play()
        # Actualización inmediata además de la que traerá la señal/temporizador.
        self._sync_play_button()

    def _on_state_changed(self, _state) -> None:
        self._sync_play_button()

    def _sync_play_button(self) -> None:
        is_playing = self.player.playbackState() == QMediaPlayer.PlayingState
        self.play_button.setText("⏸" if is_playing else "▶")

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
        self._apply_position(position_ms)

    def _poll_player_state(self) -> None:
        """Respaldo del temporizador: refresca posición y botón de play aunque las señales fallen."""
        self._apply_position(self.player.position())
        self._sync_play_button()

    def _apply_position(self, position_ms: int) -> None:
        if not self.seek_slider.isSliderDown():
            self.seek_slider.setValue(position_ms)
        self._refresh_time_label(position_ms)
        self.position_changed_seconds.emit(position_ms / 1000)

    def _on_media_status_changed(self, status) -> None:
        if status == QMediaPlayer.EndOfMedia:
            self.playback_finished.emit()
            self._sync_play_button()

    def _refresh_time_label(self, position_ms: Optional[int] = None) -> None:
        current_ms = position_ms if position_ms is not None else self.player.position()
        current = format_seconds(current_ms / 1000)
        total = format_seconds(self._duration_ms / 1000)
        self.time_label.setText(f"{current} / {total}")

    # --- Pantalla completa ---

    def _toggle_fullscreen(self) -> None:
        if self._is_fullscreen:
            self._exit_fullscreen()
        else:
            self._enter_fullscreen()

    def _enter_fullscreen(self) -> None:
        if self._is_fullscreen:
            return
        self._is_fullscreen = True

        container = _FullScreenContainer(self)
        container.escape_requested.connect(self._exit_fullscreen)
        self._fullscreen_container = container

        # Reparenta el video y los controles (como QWidgets, no como
        # layouts) dentro de la ventana de pantalla completa; el video
        # queda libre para ocupar todo el espacio disponible.
        self.video_container_layout.removeWidget(self.video_widget)
        self.video_container_layout.removeWidget(self.controls_widget)

        container.layout_.addWidget(self.video_widget, 1)
        container.layout_.addWidget(self.controls_widget)

        container.showFullScreen()
        self.fullscreen_button.setText("⤢")
        self.video_widget.setFocus()

    def _exit_fullscreen(self) -> None:
        if not self._is_fullscreen or self._fullscreen_container is None:
            return
        self._is_fullscreen = False
        container = self._fullscreen_container
        self._fullscreen_container = None

        container.layout_.removeWidget(self.video_widget)
        container.layout_.removeWidget(self.controls_widget)

        self.video_container_layout.addWidget(self.video_widget, 1)
        self.video_container_layout.addWidget(self.controls_widget)

        container.close()
        container.deleteLater()
        self.fullscreen_button.setText("⛶")

    def closeEvent(self, event: QEvent) -> None:  # noqa: N802
        self._progress_timer.stop()
        self._exit_fullscreen()
        super().closeEvent(event)
