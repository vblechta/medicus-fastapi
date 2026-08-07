import logging
from logging.handlers import RotatingFileHandler

# Nastavení logování s rotací
logging.basicConfig(
    level=logging.INFO,
    format='[%(levelname).1s] %(asctime)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        RotatingFileHandler(
            'log/log.log',           # Cesta k log souboru
            maxBytes=5 * 1024 * 1024, # Maximální velikost souboru 5 MB
            backupCount=50            # Počet záložních souborů
        ),
        logging.StreamHandler()  # Logování na konzoli
    ]
)

# Vytvoření loggeru
logger = logging.getLogger("medicus")
