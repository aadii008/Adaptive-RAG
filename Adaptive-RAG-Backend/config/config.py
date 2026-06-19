from pathlib import Path
from typing import Optional

import yaml

class Config:

    def __init__(self, config_file: Optional[str] = None):
      
        base_path = Path(__file__).parent
        config_path = (
            base_path / "prompts.yaml"
            if config_file is None
            else Path(config_file)
        )

        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f) or {}

    def prompt(self, key: str) -> str:
        try:
            return self.config["prompts"][key]
        except KeyError as e:
            raise KeyError(
                f"Prompt '{key}' not found in YAML config. "
                f"Available keys: {list(self.config.get('prompts', {}).keys())}"
            ) from e

config = Config()