#!/usr/bin/env python
"""
Обновляет пароли в БД с правильным bcrypt хешированием.
Используется Python bcrypt вместо PostgreSQL crypt().
"""

import sys
from pathlib import Path

# Добавить backend в path
backend_dir = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.models.auth import UserAccount
from sqlalchemy import select

# Данные пользователей (email, password)
users_to_update = [
    ("admin@isp.local", "admin"),
    ("operator@isp.local", "operator"),
    ("engineer@isp.local", "engineer"),
]


def update_passwords():
    """Обновляет пароли всех пользователей с bcrypt хешированием"""
    db = SessionLocal()
    try:
        updated_count = 0
        for email, password in users_to_update:
            user = db.execute(
                select(UserAccount).where(UserAccount.email == email)
            ).scalar_one_or_none()

            if user:
                password_hash = hash_password(password)
                user.password_hash = password_hash
                db.add(user)
                updated_count += 1
                print(f"✓ Обновлен пароль для {email}")
            else:
                print(f"✗ Пользователь {email} не найден")

        db.commit()
        print(f"\n✓ Успешно обновлено {updated_count} пользователей")
        return True
    except Exception as e:
        db.rollback()
        print(f"\n✗ Ошибка при обновлении пароля: {e}")
        return False
    finally:
        db.close()


if __name__ == "__main__":
    success = update_passwords()
    sys.exit(0 if success else 1)
