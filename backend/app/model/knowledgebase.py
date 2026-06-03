from sqlalchemy import Column, Integer, String, TIMESTAMP
from model.base import Base


class KnowledgeBase(Base):
    __tablename__ = "knowledgebases"
    id = Column(Integer, primary_key=True, autoincrement=True)  # 主键
    user_id = Column(Integer, nullable=False)  # 用户 ID
    file_name = Column(String(255), nullable=False)  # 文件名称
    created_at = Column(
        TIMESTAMP, nullable=False, server_default="CURRENT_TIMESTAMP"
    )  # 创建时间
    updated_at = Column(
        TIMESTAMP, nullable=False, server_default="CURRENT_TIMESTAMP"
    )  # 更新时间
