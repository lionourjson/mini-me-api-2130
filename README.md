# Mini member profile API

FastAPI implementation of `GET` and `PATCH /api/mini/me`, backed by SQLAlchemy 2 and PostgreSQL. The API returns only a boolean `phone_bound`; it never stores or serializes a phone number. `X-Member-Id` is a local integration seam and must be replaced with the platform's authenticated member dependency.

## Run

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL='postgresql+psycopg://postgres@127.0.0.1:5432/clawhunt_2130_test'
alembic upgrade head
uvicorn app.main:app --reload
```

On Windows, activate the environment with `.venv\\Scripts\\activate` and set `DATABASE_URL` with `$env:DATABASE_URL=...` in PowerShell. The database must exist before migration.

## Test

The integration tests use PostgreSQL, the same engine family as deployment. With the database created and migrated, run:

```sh
pytest
```

Test suite: **27 tests** (7 API behavior tests and 20 contact detector examples). All sample data is fictional. Tests remove their seeded rows after each fixture.

## Configuration and integration points

- `DATABASE_URL`: SQLAlchemy PostgreSQL URL. Defaults to the local task test database.
- `WECHAT_ACCESS_TOKEN`: local stub token value; the cached `access_token_cache` is the adapter seam to the platform access-token control plane.
- `MSG_SEC_CHECK_RISK_MARKERS`: comma-separated markers for the deterministic local `msgSecCheck` stub. Replace `_local_msg_sec_check` with the platform's WeChat content-security adapter before production; adapter errors fail closed with HTTP 503.
- Avatar ownership is checked against `mini_uploaded_files`, representing the platform file service's upload ownership response. Replace this lookup with the authenticated platform file-service adapter.
- The `X-Member-Id` header is for local integration only. Production must inject identity from the platform authentication middleware.

PATCH accepts `nickname` (1–20 characters), `avatar_url`, `position` (at most 20 characters), and `bio` (at most 200 characters). Other JSON keys are ignored and returned as `ignored_fields`. A new avatar URL must belong to the authenticated member. Text fields are checked for contact patterns and content safety. Successful changes are immediate; each changed field gets an audit row with old and new values in the same transaction.

## 本单范围

| 要求 | 实现 | 验证 |
| --- | --- | --- |
| GET 返回 nickname、avatar_url、position、bio、auth_status、enterprise_role、phone_bound 布尔值、认证企业卡片和 has_pending_enterprise_change；不返回手机号 | `app/mini/me.py`, `app/mini/models.py` | GET 响应键和 `phone_bound` 类型断言 |
| PATCH 只修改 nickname、avatar_url、position、bio；校验长度、本人上传文件；其他字段忽略并列入 ignored_fields；即时生效 | `app/mini/me.py` | PATCH 字段、忽略字段及长度测试 |
| 文本字段检测联系方式，命中返回 422 CONTACT_NOT_ALLOWED | `app/mini/contact_pattern.py`, `app/mini/me.py` | 20 条虚构样例和接口 422 测试 |
| 文本调用本地 msgSecCheck 接口桩与 access_token 缓存；命中风险返回 422 CONTENT_RISKY | `app/mini/security.py`, `app/mini/me.py` | 风险桩接口测试 |
| 修改写审计日志，记录字段名与前后值 | `app/mini/audit.py`, `app/mini/models.py` | 审计字段断言 |
| 交付接口、检测函数、pytest 测试、README 与迁移 | `app/`, `tests/`, `migrations/`, `README.md` | pytest 与 Alembic |

边界情况：未认证或身份格式错误返回 401；资料不存在返回 404；空昵称与字段超长由请求校验返回 422；被忽略字段不会写审计日志；相同值不会生成重复审计；内容安全适配器故障返回 503；未认证企业不输出企业卡片。

## 验收标准（逐字原文）

1. pytest 覆盖查询、修改个人字段、非个人字段被忽略并列入 ignored_fields、文本含手机号 422、内容风险 422
2. 测试断言 GET /api/mini/me 响应中只有 phone_bound 布尔值，没有手机号
3. 联系方式模式检测函数对 20 条虚构样例（10 条含联系方式、10 条不含）全部判断正确
4. 测试断言修改后审计日志记录了字段名与前后值
