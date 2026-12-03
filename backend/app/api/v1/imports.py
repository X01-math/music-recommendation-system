import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.db.session import get_db
from app.models import OperationLog, User
from app.services.import_service import import_songs, read_table

router = APIRouter(prefix="/admin", tags=["数据导入"])

ALLOWED_SUFFIXES = {".csv", ".xlsx"}
MAX_FILE_SIZE = 20 * 1024 * 1024


@router.post("/import/songs")
async def upload_songs(
    file: UploadFile = File(...),
    source: str = "manual",
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=400, detail="仅支持 .csv 或 .xlsx 文件")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="文件不能超过 20MB")

    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(content)
            tmp_path = Path(tmp.name)
        dataframe = read_table(tmp_path)
        result = import_songs(db, dataframe, default_source=source)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        if tmp_path:
            tmp_path.unlink(missing_ok=True)

    summary = result.to_dict()
    db.add(
        OperationLog(
            user_id=admin.id,
            action="导入歌曲",
            detail=f"文件={file.filename}，导入={summary.get('imported', 0)}，"
                   f"重复跳过={summary.get('skipped_duplicate', 0)}，"
                   f"无效跳过={summary.get('skipped_invalid', 0)}",
        )
    )
    db.commit()
    return summary
