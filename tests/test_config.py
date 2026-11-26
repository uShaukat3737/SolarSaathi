from pathlib import Path
from tempfile import TemporaryDirectory
import os
import unittest


class ConfigTest(unittest.TestCase):
    def test_loads_local_env_without_overwriting_existing_values(self):
        from app.config import load_local_env

        with TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text(
                '# comment\nSOLARSAATHI_LLM_API_KEY="local-key"\nSOLARSAATHI_LLM_MODEL=llama-test\n',
                encoding="utf-8",
            )
            old_key = os.environ.get("SOLARSAATHI_LLM_API_KEY")
            old_model = os.environ.get("SOLARSAATHI_LLM_MODEL")
            try:
                os.environ.pop("SOLARSAATHI_LLM_API_KEY", None)
                os.environ["SOLARSAATHI_LLM_MODEL"] = "existing-model"
                load_local_env(path)
                self.assertEqual(os.environ["SOLARSAATHI_LLM_API_KEY"], "local-key")
                self.assertEqual(os.environ["SOLARSAATHI_LLM_MODEL"], "existing-model")
            finally:
                if old_key is None:
                    os.environ.pop("SOLARSAATHI_LLM_API_KEY", None)
                else:
                    os.environ["SOLARSAATHI_LLM_API_KEY"] = old_key
                if old_model is None:
                    os.environ.pop("SOLARSAATHI_LLM_MODEL", None)
                else:
                    os.environ["SOLARSAATHI_LLM_MODEL"] = old_model
