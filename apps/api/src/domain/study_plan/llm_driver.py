import os
import logging
from openai import AzureOpenAI
from typing import Protocol

class ILlmDriver(Protocol):

    def generate(self, prompt: str) -> str:
        ...

class LlmDriver:

    def __init__( self,logger: logging.Logger):
       self.logger = logger

    # LLM呼び出し
    def generate(self, prompt: str) -> str:
        self.logger.info("AZURE_OPENAI_API_KEY="+os.getenv("AZURE_OPENAI_API_KEY"))
        self.logger.info("AZURE_OPENAI_ENDPOINT="+os.getenv("AZURE_OPENAI_ENDPOINT"))
        self.logger.info("AZURE_OPENAI_API_VERSION="+os.getenv("AZURE_OPENAI_API_VERSION"))
        self.logger.info("AZURE_AI_MODEL_DEPLOYMENT_NAME="+os.getenv("AZURE_AI_MODEL_DEPLOYMENT_NAME"))
        self.logger.info("HTTP_PROXY="+os.environ.get("HTTP_PROXY"))
        self.logger.info("HTTPS_PROXY="+os.environ.get("HTTPS_PROXY"))

        # AzureOpenAI(LLM呼び出し)
        try:
          client = AzureOpenAI(
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION")
          )
          response = client.chat.completions.create(
            model=os.getenv("AZURE_AI_MODEL_DEPLOYMENT_NAME"),
            messages=[
              {
                "role": "user",
                "content": f"{prompt}"
              }
            ]
          )
        except Exception as ex:
           self.logger.exception("Azure OpenAI call failed")
           raise
        
        return response.choices[0].message.content
    
