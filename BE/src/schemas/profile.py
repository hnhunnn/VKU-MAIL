from pydantic import BaseModel, Field


class ProfileSessionRequest(BaseModel):
    session_token: str = Field(min_length=1)


class StudentProfile(BaseModel):
    student_name: str = ""
    student_id: str = ""
    home_class: str = ""
    class_module: str = ""
    course_name: str = ""
    phone: str = ""
    default_lecturer_email: str = ""
    default_lecturer_name: str = ""


class ProfileResponse(BaseModel):
    profile: StudentProfile


class SaveProfileRequest(StudentProfile):
    session_token: str = Field(min_length=1)
