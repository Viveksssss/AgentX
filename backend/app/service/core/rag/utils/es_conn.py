import logging
import re
import time
import os
import json

import copy
from elasticsearch import Elasticsearch
from elasticsearch_dsl import UpdateByQuery, Q, Search, Index
from service.core.rag.utils import singleton
from service.core.api.utils.file_utils import get_project_base_directory
from service.core.rag.utils.doc_store_conn import (
    MatchExpr,
    OrderByExpr,
    MatchTextExpr,
    MatchDenseExpr,
    FusionExpr,
)
from service.core.rag.nlp import is_english
from dotenv import load_dotenv

load_dotenv()
