"""
The module contains the Translator class, which is called when a translation is required.

Author: Ivan Khrop
Date: 01.08.2024
"""

from openai import OpenAI

import json
from pathlib import Path
import tomllib
import re


class Translator:
    """
    Singleton that represents a translator.

    Attributes
    ----------
    prompt: dict[str, str]
        Prompt that is used for translation
    model: OpenAI
        Model that is used for translation
    """

    prompt: dict
    model: OpenAI

    def __new__(cls):
        """Create a new instance of class."""
        if not hasattr(cls, "instance"):
            instance = super(Translator, cls).__new__(cls)

            # read prompt
            path = Path(__file__).parent.parent.joinpath("llama3_translation.json")
            with open(path) as f:
                instance.prompt = json.load(f)

            # create a model
            # get end-point connection credentials
            SERVERS_FILE = Path(__file__).parent.parent.parent.parent.joinpath("llm_servers.toml")

            with open(SERVERS_FILE, "rb") as f:
                servers = tomllib.load(f)

            # initialize a model and all other field of this class instance
            instance.model = OpenAI(
                base_url=servers["llama3"]["base_url"], api_key=servers["llama3"]["api_key"]
            )

            cls.instance = instance

        return cls.instance

    def get_llm_response(
        self, messages: list[dict[str, str]], max_tokens: int = 1024, temperature: float = 0.2
    ) -> str:
        """
        Collect answer from LLAMA3 for list of messages.

        Parameters
        ----------
        messages: list[dict[str, str]]
            Messages for llama3 to be processed
        max_tokens: int
            Maximal number ! Add here !
        temperature: float
            Degree of freedom for experimenting in the output. Range = [0.0, 1.0].
            The lower the value the more deterministic is the output

        Returns
        -------
        str:
            Answer of model to the provided messages
        """
        # call the model
        response = self.instance.model.chat.completions.create(
            messages=messages,
            model="azureai",
            max_tokens=max_tokens,
            temperature=temperature,
            response_format={"type": "json_object"},
        )

        return response.choices[0].message.content


def is_valid(json_string: str) -> bool:
    """
    Check if the input is a valid json-sting.

    Parameters
    ----------
    json_string : str
        String that must be checked

    Returns
    -------
    bool
        If a valid string is provided, returns True
        Otherwise returns False

    """
    try:
        json.loads(json_string)
        return True
    except ValueError:
        return False


def query(text: str, language: str) -> str:
    """
    Make a query for model using provided prompt and text.

    Parameters
    ----------
    text: str
        Text that must be translated
    language: str
        Target language.

    Returns
    -------
    str
        Answer of model to the query
    """
    # check possible languages
    assert language in ["EN", "DE", "NL"], "The desired language is not supported"

    # get translator
    translator = Translator()

    # make list of messages from the desired prompt
    messages = []
    for role in translator.prompt:
        new_message = dict()
        new_message["role"] = role
        try:
            new_message["content"] = translator.prompt[role].format(text=text, lang=language)
        except Exception:
            new_message["content"] = translator.prompt[role]

        messages.append(new_message)

    # the result of translation can be much larger
    max_tokens = 2048

    return translator.get_llm_response(messages=messages, temperature=0.02, max_tokens=max_tokens)


def query_blocks(blocks: list[dict[str, str]], language: str) -> list[dict[str, str]]:
    """
    Make a query for model for several blocks simultaneously.

    Parameters
    ----------
    blocks: list[dict[str, str]]
        Text that must be translated
    language: str
        Target language.

    Returns
    -------
    list[dict[str, str]]
        Answer of model to the query
    """
    # check possible languages
    assert language in ["EN", "DE", "NL"], "The desired language is not supported"

    # get translator
    translator = Translator()

    # make list of messages from the desired prompt
    messages = []
    for role in translator.prompt:
        new_message = dict()
        new_message["role"] = role
        try:
            new_message["content"] = translator.prompt[role].format(blocks=blocks, lang=language)
        except Exception:
            new_message["content"] = translator.prompt[role]

        messages.append(new_message)

    # the result of translation can be much larger
    max_tokens = 8000  # maximum value possible ???

    # get answer
    answer = translator.get_llm_response(messages=messages, temperature=0.02, max_tokens=max_tokens)
    answer = answer_processing(answer)
    # not the best way, but what else can we undertake ??? Otherwise translate each block separately

    if is_valid(answer):
        return json.loads(answer)
    else:
        print("TRANSLATION FAILED !!!")
        print(messages)
        print(50 * "=")
        print(answer)
        print(50 * "=")
        return blocks


def answer_processing(answer: str) -> str:
    """
    Make some adjustments in translation answer.

    Parameters
    ----------
    answer: str
        String to be checked

    Returns
    -------
    str
        String after refinement.
    """
    # funny staff !!! llama3 forgets to close square brackets !!! we need to help her
    if answer[-1] != "]":
        answer += "]"

    # delete bytes and change slashes
    answer = re.sub(r"\\x[0-9A-Fa-f]{0,}", "", answer)

    # check closing quotes and opening quotes and also near quotes !!!
    # because sometimes LLaMa3 returns incorrect strings
    answer = re.sub(r"'}", '"}', answer)
    answer = re.sub(r"{'", '"{', answer)
    answer = re.sub(r'""', '"', answer)

    # sometimes llama forgets to use correct double qoutes and starts like ": '"
    answer = re.sub(r"\": '", '": "', answer)

    # get rid of back slash
    answer = re.sub(r"\\", "", answer)

    return answer
