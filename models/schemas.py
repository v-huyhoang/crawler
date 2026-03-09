from pydantic import BaseModel, Field

class ResultSchema(BaseModel):
    title: str = Field(description="The title of the workflow")
    description: str = Field(description="The description of the workflow")
    url: str = Field(description="The URL of the workflow")
    name: str = Field(description="The name of the workflow")

class JobSchema(BaseModel):
    title: str = Field(description="Mô tả chức danh công việc, ví dụ: Business Analyst, ReactJS Developer,...")
    company: str = Field(description="Tên công ty tuyển dụng.")
    salary: str = Field(description="Mức lương, ví dụ: 15-20 triệu, Thoả thuận,...")
    location: str = Field(description="Địa điểm làm việc, ví dụ: Hà Nội, Hồ Chí Minh,...")
    experience: str = Field(description="Yêu cầu kinh nghiệm, ví dụ: 1 năm, 2 năm, Không yêu cầu,...")
    url: str = Field(description="URL chi tiết của công việc đó.")
 