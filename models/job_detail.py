from pydantic import BaseModel, Field
from typing import Optional, List

class JobDetailSchema(BaseModel):
    description: str = Field(description="Mô tả công việc chi tiết")
    requirements: str = Field(description="Yêu cầu đối với ứng viên")
    benefits: str = Field(description="Quyền lợi và chế độ đãi ngộ")
    deadline: Optional[str] = Field(description="Hạn nộp hồ sơ")
    keywords: List[str] = Field(default_factory=list, description="Các từ khóa kỹ thuật (ví dụ: Python, React, AWS)")
