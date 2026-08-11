"""
bitacora_app.core.write_queue
────────────────────────────────
Cola asíncrona de escritura a disco (HDD). Idéntica en
comportamiento a la de v5.1: un solo hilo consumidor, cola
acotada (maxsize=100) para no acumular memoria si el disco
se atora, y logging de errores sin tumbar el hilo.
"""

import queue
import threading


class WriteQueue:
    def __init__(self, logger, maxsize: int = 100):
        self._logger = logger
        self._queue: queue.Queue = queue.Queue(maxsize=maxsize)
        self._hilo = threading.Thread(
            target=self._consumir, daemon=True
        )
        self._hilo.start()

    def encolar(self, func, *args, **kwargs) -> None:
        try:
            self._queue.put((func, args, kwargs), block=False)
        except queue.Full:
            self._logger.error(f"Cola saturada: {func.__name__}")

    def detener(self) -> None:
        """Señal de paro para el hilo consumidor (al cerrar la app)."""
        self._queue.put(None)

    def _consumir(self) -> None:
        while True:
            tiene_tarea = False
            try:
                tarea = self._queue.get(timeout=1)
                tiene_tarea = True
                if tarea is None:
                    break
                func, args, kwargs = tarea
                func(*args, **kwargs)
            except queue.Empty:
                continue
            except Exception as exc:
                self._logger.error(f"Cola: {type(exc).__name__}: {exc}")
            finally:
                if tiene_tarea:
                    try:
                        self._queue.task_done()
                    except Exception:
                        pass