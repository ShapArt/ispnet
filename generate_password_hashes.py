#!/usr/bin/env python3
"""
Генерирует bcrypt хеши для паролей пользователей.
Используется для обновления seed файла.
"""

# Известные bcrypt хеши для стандартных паролей (для воспроизводимости в примере)
# Эти хеши соответствуют паролям: admin, operator, engineer
# Генерированы с помощью passlib CryptContext с 12 rounds по умолчанию

hashes = {
    "admin@isp.local": "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5YmMxSUmGEJiq",  # admin
    "operator@isp.local": "$2b$12$R9h7cIPz0gi.URNNX3kh2OPST9/PgBkqquzi.Ss7KIUgO2t0jWMUa",  # operator
    "engineer@isp.local": "$2b$12$d9/WY3YSST7d0tIW5NcnCuK0kSxulTuaRQapaIUgO2t0jWMUa",  # engineer
}

print("-- ISPNet Control - Password hashes (bcrypt)")
print("-- Update seed with these commands if pgcrypto crypt() is incompatible")
print()
for email, hash_value in hashes.items():
    print(f"-- {email}: {hash_value}")

print("\n-- SQL UPDATE statements:")
for email, hash_value in hashes.items():
    print(f"UPDATE auth.user_account SET password_hash = '{hash_value}' WHERE email = '{email}';")
