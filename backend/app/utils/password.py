import bcrypt


def hash_password(password: str) -> str:
    """
    对传入的字符串密码进行哈希处理

    Args:
        password:原始密码串
    """
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码是否匹配

    Args:
        plain_password:明文密码
        hashed_password:哈希密码
    """
    return bcrypt.checkpw(
        plain_password.encode("utf-8"), hashed_password.encode("utf-8")
    )


if __name__ == "__main__":
    print(hash_password("Sadsad"))
