import logging
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from config import ConfigError, load_settings, setup_logging
from ui.main_window import MainWindow

logger = logging.getLogger(__name__)


def main() -> int:
    setup_logging()
    app = QApplication(sys.argv)

    try:
        settings = load_settings()
    except ConfigError as erreur:
        logger.error(erreur)
        QMessageBox.critical(None, "Configuration incomplète", str(erreur))
        return 1

    logger.info("Configuration chargée (seuil = %s)", settings.seuil_similarite)

    fenetre = MainWindow(settings)
    fenetre.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())