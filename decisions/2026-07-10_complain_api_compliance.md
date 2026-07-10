# Architectural Decision Record (ADR): API Specification Compliance and 'complain' Renaming

## Context
Our project originally used the naming convention `fuman` (the Japanese word for complaints) in various parts of the codebase, including schemas, database tables (`fuman_submissions`), and router modules. 
To follow the standard OpenAPI v3.1.0 specifications described in `ふまぽAPI仕様.md` and simplify terminology, we need to unify the backend implementation endpoints under the `/api/v1` prefix and replace the word `fuman` with `complain`.

## Decision
1. **Unify Prefix to `/api/v1`**:
   Rename and map all compliant routes under `/api/v1` (e.g., `/api/v1/deepdive-questions`, `/api/v1/complains`, `/api/v1/issues`).
2. **Rename Database Table**:
   Rename `fuman_submissions` to `complains` inside `schema.sql`. Rename table columns from `raw_text` to `complain_text` and `user_id` to `user_name` to fit input requests.
3. **Pydantic Model Refactoring**:
   Update `src/schemas.py` to match the OpenAPI request/response shapes. Expose standard responses including points and status enums.
4. **Rename Backend Files**:
   - `backend/src/routers/fuman.py` -> `backend/src/routers/complain.py`
   - `backend/src/routers/dashboard.py` -> `backend/src/routers/issues.py`
5. **Preserve Compatibility**:
   Keep supporting existing routes (like locations or map-points) but transition their core models to the compliant ones.

## Consequences
- The API is now strictly compliant with the frontend/OpenAPI v3.1.0 schema specification.
- Readability of the database and backend code is improved by utilizing standard English terminology (`complain`) instead of localized Japanese keywords (`fuman`).
- Unit tests are fully aligned and verified.
