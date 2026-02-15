from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    SUPER_ADMIN = "super_admin"
    SCHOOL_ADMIN = "school_admin"
    TEACHER = "teacher"
    STUDENT = "student"

class SubscriptionStatus(str, Enum):
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    TRIALING = "trialing"

class SubscriptionPlan(str, Enum):
    MONTHLY = "monthly"
    ANNUAL = "annual"

class LessonType(str, Enum):
    TEXT = "text"
    VIDEO = "video"
    FILE = "file"

class QuestionType(str, Enum):
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    SHORT_ANSWER = "short_answer"

# Base model configuration
class BaseDBModel(BaseModel):
    model_config = ConfigDict(extra="ignore")

# Tenant/School models
class TenantCreate(BaseModel):
    school_name: str
    tenant_slug: str
    admin_email: EmailStr
    admin_password: str
    admin_first_name: str
    admin_last_name: str

class Tenant(BaseDBModel):
    id: str
    school_name: str
    slug: str
    is_active: bool = True
    created_at: str

# User models
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    role: UserRole
    tenant_id: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str
    tenant_slug: Optional[str] = None

class User(BaseDBModel):
    id: str
    email: str
    first_name: str
    last_name: str
    role: str
    tenant_id: str
    is_active: bool = True
    created_at: str

class UserResponse(User):
    pass

# Auth models
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    tenant: Optional[Tenant] = None

class TenantSignupResponse(BaseModel):
    tenant: Tenant
    admin: UserResponse
    tokens: TokenResponse

# Subscription models
class Subscription(BaseDBModel):
    id: str
    tenant_id: str
    plan: str
    status: str
    current_period_end: Optional[str] = None
    stripe_subscription_id: Optional[str] = None
    created_at: str
    updated_at: str

class SubscriptionCreate(BaseModel):
    tenant_id: str
    plan: SubscriptionPlan

# Course models
class CourseCreate(BaseModel):
    title: str
    description: str
    thumbnail_url: Optional[str] = None

class Course(BaseDBModel):
    id: str
    tenant_id: str
    title: str
    description: str
    thumbnail_url: Optional[str] = None
    created_by: str
    is_published: bool = False
    created_at: str
    updated_at: str

class CourseUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    thumbnail_url: Optional[str] = None
    is_published: Optional[bool] = None

# Module models
class ModuleCreate(BaseModel):
    title: str
    description: Optional[str] = None
    order: int = 1

class Module(BaseDBModel):
    id: str
    course_id: str
    title: str
    description: Optional[str] = None
    order: int
    created_at: str

class ModuleUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    order: Optional[int] = None

# Lesson models
class LessonCreate(BaseModel):
    title: str
    lesson_type: LessonType
    content: Optional[str] = None
    video_url: Optional[str] = None
    file_url: Optional[str] = None
    order: int = 1

class Lesson(BaseDBModel):
    id: str
    module_id: str
    title: str
    lesson_type: str
    content: Optional[str] = None
    video_url: Optional[str] = None
    file_url: Optional[str] = None
    order: int
    created_at: str

class LessonUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    video_url: Optional[str] = None
    file_url: Optional[str] = None
    order: Optional[int] = None

# Quiz models
class QuestionOption(BaseModel):
    text: str
    is_correct: bool = False

class QuestionCreate(BaseModel):
    question_text: str
    question_type: QuestionType
    options: Optional[List[QuestionOption]] = None
    correct_answer: Optional[str] = None
    points: int = 1

class Question(BaseDBModel):
    id: str
    quiz_id: str
    question_text: str
    question_type: str
    options: Optional[List[Dict[str, Any]]] = None
    correct_answer: Optional[str] = None
    points: int
    order: int

class QuizCreate(BaseModel):
    title: str
    description: Optional[str] = None
    module_id: str
    passing_score: int = 70
    time_limit_minutes: Optional[int] = None
    questions: List[QuestionCreate] = []

class Quiz(BaseDBModel):
    id: str
    course_id: str
    module_id: str
    title: str
    description: Optional[str] = None
    passing_score: int
    time_limit_minutes: Optional[int] = None
    created_at: str

# Quiz attempt models
class AnswerSubmission(BaseModel):
    question_id: str
    answer: str

class QuizAttemptSubmit(BaseModel):
    quiz_id: str
    answers: List[AnswerSubmission]

class QuizAttempt(BaseDBModel):
    id: str
    quiz_id: str
    student_id: str
    tenant_id: str
    score: float
    passed: bool
    answers: List[Dict[str, Any]]
    started_at: str
    completed_at: str

# Enrollment models
class EnrollmentCreate(BaseModel):
    course_id: str
    student_id: str

class Enrollment(BaseDBModel):
    id: str
    tenant_id: str
    course_id: str
    student_id: str
    enrolled_at: str
    is_active: bool = True

# Progress models
class ProgressUpdate(BaseModel):
    lesson_id: str
    completed: bool

class Progress(BaseDBModel):
    id: str
    enrollment_id: str
    lesson_id: str
    completed: bool
    completed_at: Optional[str] = None

# Forum models
class ForumCreate(BaseModel):
    course_id: str
    title: str
    description: Optional[str] = None

class Forum(BaseDBModel):
    id: str
    course_id: str
    tenant_id: str
    title: str
    description: Optional[str] = None
    created_by: str
    created_at: str

class ForumPostCreate(BaseModel):
    content: str
    parent_post_id: Optional[str] = None

class ForumPost(BaseDBModel):
    id: str
    forum_id: str
    author_id: str
    content: str
    parent_post_id: Optional[str] = None
    created_at: str
    updated_at: str

# Certificate models
class Certificate(BaseDBModel):
    id: str
    tenant_id: str
    course_id: str
    student_id: str
    issue_date: str
    certificate_url: str

# AI models
class AIContentRequest(BaseModel):
    prompt: str
    context_type: str  # "course", "lesson", "quiz"
    additional_context: Optional[Dict[str, Any]] = None

class AIContentResponse(BaseModel):
    content: str
    suggestions: Optional[List[str]] = None

# Payment models
class PaymentTransaction(BaseDBModel):
    id: str
    session_id: str
    tenant_id: str
    amount: float
    currency: str
    payment_status: str
    metadata: Optional[Dict[str, Any]] = None
    created_at: str
    updated_at: str
