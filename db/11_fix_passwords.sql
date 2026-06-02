-- Refresh demo passwords after every seed run.
-- pgcrypto crypt(..., gen_salt('bf')) produces bcrypt-style hashes accepted by passlib bcrypt.
UPDATE auth.user_account
SET password_hash = crypt('admin', gen_salt('bf')), is_active = true, updated_at = now()
WHERE email = 'admin@isp.local';

UPDATE auth.user_account
SET password_hash = crypt('operator', gen_salt('bf')), is_active = true, updated_at = now()
WHERE email = 'operator@isp.local';

UPDATE auth.user_account
SET password_hash = crypt('engineer', gen_salt('bf')), is_active = true, updated_at = now()
WHERE email = 'engineer@isp.local';

UPDATE auth.user_account
SET password_hash = crypt('ivanov', gen_salt('bf')), is_active = true, updated_at = now()
WHERE email = 'ivanov@isp.local';

-- Ensure portal user is connected with Ivanov customer and has the customer role.
INSERT INTO auth.user_role(user_id, role_id)
SELECT u.user_id, r.role_id
FROM auth.user_account u
JOIN auth.role r ON r.code = 'customer'
WHERE u.email = 'ivanov@isp.local'
ON CONFLICT DO NOTHING;

INSERT INTO crm.customer_user_link(customer_id, user_id, relation)
SELECT c.customer_id, u.user_id, 'owner'
FROM crm.customer c
JOIN auth.user_account u ON u.email = 'ivanov@isp.local'
WHERE c.full_name = 'Иванов Иван'
ON CONFLICT DO NOTHING;
