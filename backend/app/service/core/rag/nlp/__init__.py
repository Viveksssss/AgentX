from . import rag_tokenizer
import re
import copy
from collections import Counter
import logging
import chardet
from service.core.rag.utils import num_tokens_from_string
from PIL import Image


def is_english(texts):
    eng = 0
    if not texts:
        return False
    for t in texts:
        if re.match(r"[ `a-zA-Z.,':;/\"?<>!\(\)-]", t.strip()):
            eng += 1
    if eng / len(texts) > 0.8:
        return True
    return False
