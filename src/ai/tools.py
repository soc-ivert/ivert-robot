from src.storage.database import Database, User
from src.vision.face_detector import FaceDetector
from src.core.logger import get_logger
import csv
import io
import json
import time
from pathlib import Path
import requests

CSV_URL = "https://docs.google.com/spreadsheets/d/1mczDhNyTWzaYcBsdgghKwYnCjwthzJkwHKBHmxFJ1Pc/export?format=csv&gid=0"

logger = get_logger("TOOLS")

def create_tools(db: Database, face_detector: FaceDetector):

    def check_face() -> str:
        """ Verifica se a pessoa visível na câmera já é conhecida no sistema.
        
        Execute esta ferramenta imediatamente no início de qualquer interação para identificar o usuário. 
        O retorno indicará o nome da pessoa ou se ela ainda não foi cadastrada.

        Returns:
            str: O nome da pessoa caso ela seja conhecida; 
                 "Desconhecido" se a pessoa não possuir cadastro;
                 "Nenhum rosto detectado na câmera" se não houver ninguém visível.
        """
        logger.info("Chamada a check_face()")

        encoding = face_detector.get_current_encoding()

        if encoding is None:
            logger.info("Nenhum rosto encontrado na chamada a check_face")
            return "Nenhum rosto detectado na câmera"
        
        result = db.search_by(column="encoding",value=encoding) 

        if result:
            logger.info("check_face retornando: %s", result[0].name)
            return result[0].name
        else:
            logger.info("check_face retornando: Desconhecido")
            return "Desconhecido"

    def signup(name: str) -> bool:
        """ Cadastra a pessoa atualmente visível na câmera no banco de dados.
        
        Execute esta ferramenta SOMENTE quando o usuário demonstrar a intenção explícita de se cadastrar 
        ou após ele confirmar a oferta de cadastro. É necessário coletar somente o nome da pessoa antes 
        de chamar esta função.

        Args:
            name: O nome do usuário a ser cadatrado.

        Returns:
            bool: True se o cadastro foi realizado com sucesso. 
                  False se falhar (geralmente porque nenhum rosto foi detectado ou posicionado corretamente na câmera).
        """

        try:
            encoding = face_detector.get_current_encoding()

            if encoding is None:
                logger.warning("Signup falhou: nenhum encoding detectado.")
                return False

            user = db.insert(User(name=name, encoding=encoding))
            logger.info("Cadastrado com sucesso no banco: %s", user)
            return True

        except Exception:
            logger.exception("Erro em signup")
            return False


    def get_eventos() -> list[dict]:
        """ Obtém a lista de eventos ativos do instituto.

        Returns:
            list[dict]: Lista de eventos, cada um como um dicionário com as colunas da planilha. 
            Retorna uma Lista vazia se nenhum evento estiver disponível.
        """
        cache_path = Path("data/events.json")
        ttl_seconds = 24 * 60 * 60

        cache = None
        if cache_path.exists():
            try:
                with cache_path.open("r", encoding="utf-8") as f:
                    cache = json.load(f)
            except (json.JSONDecodeError, OSError) as e:
                cache = None

        if cache and (time.time() - cache["timestamp"]) < ttl_seconds:
            logger.info("get_eventos retornando do cache")
            return cache["eventos"]

        try:
            response = requests.get(CSV_URL, timeout=8)
            response.raise_for_status()
            reader = csv.DictReader(io.StringIO(response.text))
            eventos = [dict(row) for row in reader]
        except Exception as e:
            logger.warning("Falha ao buscar eventos, usando cache existente: %s", e)
            return cache["eventos"] if cache else []

        cache_path.parent.mkdir(parents=True, exist_ok=True)
        with cache_path.open("w", encoding="utf-8") as f:
            json.dump({"eventos": eventos, "timestamp": time.time()}, f, ensure_ascii=False, indent=2)

        logger.info("get_eventos retornando %d eventos da planilha", len(eventos))
        return eventos
            
    return [signup, check_face, get_eventos]