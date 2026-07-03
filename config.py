from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    GROQ_API_KEY: str = ""
    MODEL_NAME: str = "llama-3.3-70b-versatile"
    MAX_REFLECTION_RETRIES: int = 2
    REFLECTION_THRESHOLD: int = 7       # score below this triggers re-improvement
    OUTPUT_DIR: str = "outputs"

    class Config:
        env_file = ".env"


settings = Settings()
