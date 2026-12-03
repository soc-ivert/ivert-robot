import logging
import os
import sys

LOG_FORMAT = "%(asctime)s [%(levelname)s] [%(name)s] %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_configured = False


def setup_logging(level: str | None = None) -> None:
    """ Configura o logging estruturado da aplicação.

    Direciona a saída para stdout com timestamp e nível de severidade,
    permitindo captura limpa pelo systemd/journald.

    Args:
        level: Nível mínimo de log (DEBUG, INFO, WARNING, ERROR, CRITICAL).
               Se omitido, utiliza a variável de ambiente LOG_LEVEL (padrão: INFO).
    """
    global _configured
    if _configured:
        return

    level_name = (level or os.getenv("LOG_LEVEL", "INFO")).upper()
    numeric_level = getattr(logging, level_name, logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT))

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # Reduz ruído de bibliotecas HTTP internas em nível INFO
    for noisy_logger in ("httpx", "httpcore", "urllib3"):
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """ Retorna um logger nomeado para uso nos módulos do projeto.

    Args:
        name: Identificador do módulo/componente (ex: 'SERVER', 'AGENT').

    Returns:
        logging.Logger: Instância de logger configurada.
    """
    return logging.getLogger(name)
