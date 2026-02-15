from fastapi import FastAPI, APIRouter, HTTPException, Header, UploadFile, File, Request
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from typing import Optional, List
import uuid
from datetime import datetime, timezone
import shutil

# Import models
from models import *
# Import utilities
from auth_utils import hash_password, verify_password, create_access_token, get_current_user_from_token, require_role
from certificate_utils import generate_certificate_pdf

# Import integrations
from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionResponse, CheckoutStatusResponse, CheckoutSessionRequest
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(title="EDHA LMS API")

# Create API router
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============================================================
# AUTH ROUTES
# ============================================================

@api_router.post("/auth/signup-school", response_model=TenantSignupResponse)
async def signup_school(tenant_data: TenantCreate):
    """Create a new school/tenant with admin user"""
    
    # Check if tenant slug already exists
    existing_tenant = await db.tenants.find_one({"slug": tenant_data.tenant_slug})
    if existing_tenant:
        raise HTTPException(status_code=400, detail="School slug already exists")
    
    # Check if admin email already exists
    existing_user = await db.users.find_one({"email": tenant_data.admin_email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create tenant
    tenant_id = str(uuid.uuid4())
    tenant_doc = {
        "id": tenant_id,
        "school_name": tenant_data.school_name,
        "slug": tenant_data.tenant_slug,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.tenants.insert_one(tenant_doc)
    
    # Create admin user
    user_id = str(uuid.uuid4())
    hashed_pwd = hash_password(tenant_data.admin_password)
    user_doc = {
        "id": user_id,
        "email": tenant_data.admin_email,
        "password": hashed_pwd,
        "first_name": tenant_data.admin_first_name,
        "last_name": tenant_data.admin_last_name,
        "role": UserRole.SCHOOL_ADMIN.value,
        "tenant_id": tenant_id,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user_doc)
    
    # Create trial subscription
    subscription_id = str(uuid.uuid4())
    subscription_doc = {
        "id": subscription_id,
        "tenant_id": tenant_id,
        "plan": SubscriptionPlan.MONTHLY.value,
        "status": SubscriptionStatus.TRIALING.value,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.subscriptions.insert_one(subscription_doc)
    
    # Generate token
    token_data = {
        "user_id": user_id,
        "email": user_doc["email"],
        "role": user_doc["role"],
        "tenant_id": tenant_id
    }
    access_token = create_access_token(token_data)
    
    # Return response
    tenant = Tenant(**{k: v for k, v in tenant_doc.items() if k != "_id"})
    user = UserResponse(**{k: v for k, v in user_doc.items() if k not in ["_id", "password"]})
    
    return TenantSignupResponse(
        tenant=tenant,
        admin=user,
        tokens=TokenResponse(access_token=access_token, user=user, tenant=tenant)
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    """Login user"""
    
    # Find user by email
    user_doc = await db.users.find_one({"email": credentials.email})
    if not user_doc:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Verify password
    if not verify_password(credentials.password, user_doc["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Check if user is active
    if not user_doc.get("is_active", True):
        raise HTTPException(status_code=401, detail="Account is inactive")
    
    # Get tenant
    tenant_doc = await db.tenants.find_one({"id": user_doc["tenant_id"]})
    tenant = Tenant(**{k: v for k, v in tenant_doc.items() if k != "_id"}) if tenant_doc else None
    
    # Generate token
    token_data = {
        "user_id": user_doc["id"],
        "email": user_doc["email"],
        "role": user_doc["role"],
        "tenant_id": user_doc["tenant_id"]
    }
    access_token = create_access_token(token_data)
    
    user = UserResponse(**{k: v for k, v in user_doc.items() if k not in ["_id", "password"]})
    
    return TokenResponse(access_token=access_token, user=user, tenant=tenant)

@api_router.get("/auth/me", response_model=UserResponse)
async def get_current_user(authorization: Optional[str] = Header(None)):
    """Get current authenticated user"""
    user_payload = get_current_user_from_token(authorization)
    user_doc = await db.users.find_one({"id": user_payload["user_id"]}, {"_id": 0, "password": 0})
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse(**user_doc)

# ============================================================
# TENANT ROUTES
# ============================================================

@api_router.get("/tenants/{tenant_id}", response_model=Tenant)
async def get_tenant(tenant_id: str, authorization: Optional[str] = Header(None)):
    """Get tenant by ID"""
    user_payload = get_current_user_from_token(authorization)
    
    tenant_doc = await db.tenants.find_one({"id": tenant_id}, {"_id": 0})
    if not tenant_doc:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    return Tenant(**tenant_doc)

# ============================================================
# USER MANAGEMENT ROUTES
# ============================================================

@api_router.post("/users", response_model=UserResponse)
async def create_user(user_data: UserCreate, authorization: Optional[str] = Header(None)):
    """Create a new user (admin/teacher/student)"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SUPER_ADMIN.value, UserRole.SCHOOL_ADMIN.value])(user_payload)
    
    # Check if email exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    hashed_pwd = hash_password(user_data.password)
    user_doc = {
        "id": user_id,
        "email": user_data.email,
        "password": hashed_pwd,
        "first_name": user_data.first_name,
        "last_name": user_data.last_name,
        "role": user_data.role.value,
        "tenant_id": user_data.tenant_id,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user_doc)
    
    return UserResponse(**{k: v for k, v in user_doc.items() if k not in ["_id", "password"]})

@api_router.get("/users", response_model=List[UserResponse])
async def list_users(
    tenant_id: Optional[str] = None,
    role: Optional[str] = None,
    authorization: Optional[str] = Header(None)
):
    """List users with optional filters"""
    user_payload = get_current_user_from_token(authorization)
    
    query = {}
    if tenant_id:
        query["tenant_id"] = tenant_id
    if role:
        query["role"] = role
    
    # Non-admins can only see their own tenant
    if user_payload["role"] not in [UserRole.SUPER_ADMIN.value, UserRole.SCHOOL_ADMIN.value]:
        query["tenant_id"] = user_payload["tenant_id"]
    
    users = await db.users.find(query, {"_id": 0, "password": 0}).to_list(1000)
    return [UserResponse(**user) for user in users]

# ============================================================
# SUBSCRIPTION ROUTES
# ============================================================

@api_router.get("/subscriptions/my-subscription", response_model=Subscription)
async def get_my_subscription(authorization: Optional[str] = Header(None)):
    """Get current user's tenant subscription"""
    user_payload = get_current_user_from_token(authorization)
    
    subscription_doc = await db.subscriptions.find_one({"tenant_id": user_payload["tenant_id"]}, {"_id": 0})
    if not subscription_doc:
        raise HTTPException(status_code=404, detail="Subscription not found")
    
    return Subscription(**subscription_doc)

# ============================================================
# PAYMENT ROUTES
# ============================================================

SUBSCRIPTION_PACKAGES = {
    "monthly": 29.00,
    "annual": 290.00
}

@api_router.post("/payments/create-checkout", response_model=CheckoutSessionResponse)
async def create_checkout_session(
    request: Request,
    package_id: str,
    origin_url: str,
    authorization: Optional[str] = Header(None)
):
    """Create Stripe checkout session for subscription"""
    user_payload = get_current_user_from_token(authorization)
    
    if package_id not in SUBSCRIPTION_PACKAGES:
        raise HTTPException(status_code=400, detail="Invalid package")
    
    amount = SUBSCRIPTION_PACKAGES[package_id]
    
    # Initialize Stripe
    api_key = os.getenv("STRIPE_API_KEY")
    host_url = origin_url
    webhook_url = f"{host_url}/api/payments/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=api_key, webhook_url=webhook_url)
    
    # Create checkout session
    success_url = f"{origin_url}/subscription/success?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{origin_url}/subscription"
    
    checkout_request = CheckoutSessionRequest(
        amount=amount,
        currency="usd",
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={
            "tenant_id": user_payload["tenant_id"],
            "user_id": user_payload["user_id"],
            "package": package_id
        }
    )
    
    session = await stripe_checkout.create_checkout_session(checkout_request)
    
    # Save transaction
    transaction_id = str(uuid.uuid4())
    transaction_doc = {
        "id": transaction_id,
        "session_id": session.session_id,
        "tenant_id": user_payload["tenant_id"],
        "amount": amount,
        "currency": "usd",
        "payment_status": "pending",
        "metadata": checkout_request.metadata,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.payment_transactions.insert_one(transaction_doc)
    
    return session

@api_router.get("/payments/checkout-status/{session_id}", response_model=CheckoutStatusResponse)
async def get_checkout_status(session_id: str, authorization: Optional[str] = Header(None)):
    """Get checkout session status"""
    user_payload = get_current_user_from_token(authorization)
    
    # Initialize Stripe
    api_key = os.getenv("STRIPE_API_KEY")
    stripe_checkout = StripeCheckout(api_key=api_key, webhook_url="")
    
    checkout_status = await stripe_checkout.get_checkout_status(session_id)
    
    # Update transaction if paid
    if checkout_status.payment_status == "paid":
        transaction = await db.payment_transactions.find_one({"session_id": session_id})
        if transaction and transaction["payment_status"] != "paid":
            await db.payment_transactions.update_one(
                {"session_id": session_id},
                {"$set": {"payment_status": "paid", "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
            
            # Update subscription
            package = transaction["metadata"].get("package")
            if package:
                await db.subscriptions.update_one(
                    {"tenant_id": user_payload["tenant_id"]},
                    {"$set": {
                        "plan": package,
                        "status": SubscriptionStatus.ACTIVE.value,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
    
    return checkout_status

@api_router.post("/payments/webhook/stripe")
async def stripe_webhook(request: Request):
    """Handle Stripe webhooks"""
    body = await request.body()
    signature = request.headers.get("Stripe-Signature")
    
    api_key = os.getenv("STRIPE_API_KEY")
    stripe_checkout = StripeCheckout(api_key=api_key, webhook_url="")
    
    try:
        webhook_response = await stripe_checkout.handle_webhook(body, signature)
        logger.info(f"Webhook received: {webhook_response.event_type}")
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Webhook error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

# ============================================================
# COURSE ROUTES
# ============================================================

@api_router.post("/courses", response_model=Course)
async def create_course(course_data: CourseCreate, authorization: Optional[str] = Header(None)):
    """Create a new course"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    course_id = str(uuid.uuid4())
    course_doc = {
        "id": course_id,
        "tenant_id": user_payload["tenant_id"],
        "title": course_data.title,
        "description": course_data.description,
        "thumbnail_url": course_data.thumbnail_url,
        "created_by": user_payload["user_id"],
        "is_published": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.courses.insert_one(course_doc)
    
    return Course(**{k: v for k, v in course_doc.items() if k != "_id"})

@api_router.get("/courses", response_model=List[Course])
async def list_courses(
    published_only: bool = False,
    authorization: Optional[str] = Header(None)
):
    """List courses"""
    user_payload = get_current_user_from_token(authorization)
    
    query = {"tenant_id": user_payload["tenant_id"]}
    if published_only:
        query["is_published"] = True
    
    courses = await db.courses.find(query, {"_id": 0}).to_list(1000)
    return [Course(**course) for course in courses]

@api_router.get("/courses/{course_id}", response_model=Course)
async def get_course(course_id: str, authorization: Optional[str] = Header(None)):
    """Get course by ID"""
    user_payload = get_current_user_from_token(authorization)
    
    course_doc = await db.courses.find_one({"id": course_id, "tenant_id": user_payload["tenant_id"]}, {"_id": 0})
    if not course_doc:
        raise HTTPException(status_code=404, detail="Course not found")
    
    return Course(**course_doc)

@api_router.put("/courses/{course_id}", response_model=Course)
async def update_course(
    course_id: str,
    course_update: CourseUpdate,
    authorization: Optional[str] = Header(None)
):
    """Update course"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    update_data = {k: v for k, v in course_update.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db.courses.update_one(
        {"id": course_id, "tenant_id": user_payload["tenant_id"]},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Course not found")
    
    course_doc = await db.courses.find_one({"id": course_id}, {"_id": 0})
    return Course(**course_doc)

@api_router.delete("/courses/{course_id}")
async def delete_course(course_id: str, authorization: Optional[str] = Header(None)):
    """Delete course"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    result = await db.courses.delete_one({"id": course_id, "tenant_id": user_payload["tenant_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Course not found")
    
    return {"message": "Course deleted successfully"}

# ============================================================
# MODULE ROUTES
# ============================================================

@api_router.post("/courses/{course_id}/modules", response_model=Module)
async def create_module(
    course_id: str,
    module_data: ModuleCreate,
    authorization: Optional[str] = Header(None)
):
    """Create a module in a course"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    # Verify course exists
    course = await db.courses.find_one({"id": course_id, "tenant_id": user_payload["tenant_id"]})
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    module_id = str(uuid.uuid4())
    module_doc = {
        "id": module_id,
        "course_id": course_id,
        "title": module_data.title,
        "description": module_data.description,
        "order": module_data.order,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.modules.insert_one(module_doc)
    
    return Module(**{k: v for k, v in module_doc.items() if k != "_id"})

@api_router.get("/courses/{course_id}/modules", response_model=List[Module])
async def list_modules(course_id: str, authorization: Optional[str] = Header(None)):
    """List modules in a course"""
    user_payload = get_current_user_from_token(authorization)
    
    modules = await db.modules.find({"course_id": course_id}, {"_id": 0}).sort("order", 1).to_list(1000)
    return [Module(**module) for module in modules]

@api_router.put("/modules/{module_id}", response_model=Module)
async def update_module(
    module_id: str,
    module_update: ModuleUpdate,
    authorization: Optional[str] = Header(None)
):
    """Update module"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    update_data = {k: v for k, v in module_update.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    result = await db.modules.update_one({"id": module_id}, {"$set": update_data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Module not found")
    
    module_doc = await db.modules.find_one({"id": module_id}, {"_id": 0})
    return Module(**module_doc)

@api_router.delete("/modules/{module_id}")
async def delete_module(module_id: str, authorization: Optional[str] = Header(None)):
    """Delete module"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    result = await db.modules.delete_one({"id": module_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Module not found")
    
    return {"message": "Module deleted successfully"}

# ============================================================
# LESSON ROUTES
# ============================================================

@api_router.post("/modules/{module_id}/lessons", response_model=Lesson)
async def create_lesson(
    module_id: str,
    lesson_data: LessonCreate,
    authorization: Optional[str] = Header(None)
):
    """Create a lesson in a module"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    # Verify module exists
    module = await db.modules.find_one({"id": module_id})
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    
    lesson_id = str(uuid.uuid4())
    lesson_doc = {
        "id": lesson_id,
        "module_id": module_id,
        "title": lesson_data.title,
        "lesson_type": lesson_data.lesson_type.value,
        "content": lesson_data.content,
        "video_url": lesson_data.video_url,
        "file_url": lesson_data.file_url,
        "order": lesson_data.order,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.lessons.insert_one(lesson_doc)
    
    return Lesson(**{k: v for k, v in lesson_doc.items() if k != "_id"})

@api_router.get("/modules/{module_id}/lessons", response_model=List[Lesson])
async def list_lessons(module_id: str, authorization: Optional[str] = Header(None)):
    """List lessons in a module"""
    user_payload = get_current_user_from_token(authorization)
    
    lessons = await db.lessons.find({"module_id": module_id}, {"_id": 0}).sort("order", 1).to_list(1000)
    return [Lesson(**lesson) for lesson in lessons]

@api_router.get("/lessons/{lesson_id}", response_model=Lesson)
async def get_lesson(lesson_id: str, authorization: Optional[str] = Header(None)):
    """Get lesson by ID"""
    user_payload = get_current_user_from_token(authorization)
    
    lesson_doc = await db.lessons.find_one({"id": lesson_id}, {"_id": 0})
    if not lesson_doc:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    return Lesson(**lesson_doc)

@api_router.put("/lessons/{lesson_id}", response_model=Lesson)
async def update_lesson(
    lesson_id: str,
    lesson_update: LessonUpdate,
    authorization: Optional[str] = Header(None)
):
    """Update lesson"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    update_data = {k: v for k, v in lesson_update.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    result = await db.lessons.update_one({"id": lesson_id}, {"$set": update_data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    lesson_doc = await db.lessons.find_one({"id": lesson_id}, {"_id": 0})
    return Lesson(**lesson_doc)

@api_router.delete("/lessons/{lesson_id}")
async def delete_lesson(lesson_id: str, authorization: Optional[str] = Header(None)):
    """Delete lesson"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    result = await db.lessons.delete_one({"id": lesson_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    return {"message": "Lesson deleted successfully"}

# ============================================================
# FILE UPLOAD ROUTE
# ============================================================

@api_router.post("/upload")
async def upload_file(file: UploadFile = File(...), authorization: Optional[str] = Header(None)):
    """Upload a file (for lessons, course thumbnails, etc.)"""
    user_payload = get_current_user_from_token(authorization)
    
    # Create uploads directory
    upload_dir = Path("/tmp/uploads")
    upload_dir.mkdir(exist_ok=True)
    
    # Generate unique filename
    file_extension = Path(file.filename).suffix
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = upload_dir / unique_filename
    
    # Save file
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Return file URL (in production, this would be a CDN/S3 URL)
    file_url = f"/api/files/{unique_filename}"
    
    return {"file_url": file_url, "filename": file.filename}

@api_router.get("/files/{filename}")
async def get_file(filename: str):
    """Serve uploaded file"""
    file_path = Path("/tmp/uploads") / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(file_path)

# ============================================================
# QUIZ ROUTES
# ============================================================

@api_router.post("/courses/{course_id}/quizzes", response_model=Quiz)
async def create_quiz(
    course_id: str,
    quiz_data: QuizCreate,
    authorization: Optional[str] = Header(None)
):
    """Create a quiz"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    # Verify course exists
    course = await db.courses.find_one({"id": course_id, "tenant_id": user_payload["tenant_id"]})
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    quiz_id = str(uuid.uuid4())
    quiz_doc = {
        "id": quiz_id,
        "course_id": course_id,
        "module_id": quiz_data.module_id,
        "title": quiz_data.title,
        "description": quiz_data.description,
        "passing_score": quiz_data.passing_score,
        "time_limit_minutes": quiz_data.time_limit_minutes,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.quizzes.insert_one(quiz_doc)
    
    # Create questions
    for idx, question_data in enumerate(quiz_data.questions):
        question_id = str(uuid.uuid4())
        question_doc = {
            "id": question_id,
            "quiz_id": quiz_id,
            "question_text": question_data.question_text,
            "question_type": question_data.question_type.value,
            "options": [opt.model_dump() for opt in question_data.options] if question_data.options else None,
            "correct_answer": question_data.correct_answer,
            "points": question_data.points,
            "order": idx + 1
        }
        await db.questions.insert_one(question_doc)
    
    return Quiz(**{k: v for k, v in quiz_doc.items() if k != "_id"})

@api_router.get("/quizzes/{quiz_id}", response_model=Quiz)
async def get_quiz(quiz_id: str, authorization: Optional[str] = Header(None)):
    """Get quiz by ID"""
    user_payload = get_current_user_from_token(authorization)
    
    quiz_doc = await db.quizzes.find_one({"id": quiz_id}, {"_id": 0})
    if not quiz_doc:
        raise HTTPException(status_code=404, detail="Quiz not found")
    
    return Quiz(**quiz_doc)

@api_router.get("/quizzes/{quiz_id}/questions", response_model=List[Question])
async def get_quiz_questions(quiz_id: str, authorization: Optional[str] = Header(None)):
    """Get quiz questions"""
    user_payload = get_current_user_from_token(authorization)
    
    questions = await db.questions.find({"quiz_id": quiz_id}, {"_id": 0}).sort("order", 1).to_list(1000)
    
    # Hide correct answers for students
    if user_payload["role"] == UserRole.STUDENT.value:
        for q in questions:
            q.pop("correct_answer", None)
            if q.get("options"):
                for opt in q["options"]:
                    opt.pop("is_correct", None)
    
    return [Question(**q) for q in questions]

@api_router.post("/quizzes/{quiz_id}/submit", response_model=QuizAttempt)
async def submit_quiz(
    quiz_id: str,
    submission: QuizAttemptSubmit,
    authorization: Optional[str] = Header(None)
):
    """Submit quiz answers and get score"""
    user_payload = get_current_user_from_token(authorization)
    
    # Get quiz
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    
    # Get questions
    questions = await db.questions.find({"quiz_id": quiz_id}, {"_id": 0}).to_list(1000)
    
    # Calculate score
    total_points = sum(q["points"] for q in questions)
    earned_points = 0
    graded_answers = []
    
    for answer in submission.answers:
        question = next((q for q in questions if q["id"] == answer.question_id), None)
        if not question:
            continue
        
        is_correct = False
        
        if question["question_type"] == QuestionType.MULTIPLE_CHOICE.value:
            if question.get("options"):
                correct_option = next((opt for opt in question["options"] if opt["is_correct"]), None)
                if correct_option and answer.answer == correct_option["text"]:
                    is_correct = True
        elif question["question_type"] == QuestionType.TRUE_FALSE.value:
            if answer.answer.lower() == question["correct_answer"].lower():
                is_correct = True
        elif question["question_type"] == QuestionType.SHORT_ANSWER.value:
            if answer.answer.strip().lower() == question["correct_answer"].strip().lower():
                is_correct = True
        
        if is_correct:
            earned_points += question["points"]
        
        graded_answers.append({
            "question_id": answer.question_id,
            "answer": answer.answer,
            "is_correct": is_correct,
            "points_earned": question["points"] if is_correct else 0
        })
    
    score_percentage = (earned_points / total_points * 100) if total_points > 0 else 0
    passed = score_percentage >= quiz["passing_score"]
    
    # Save attempt
    attempt_id = str(uuid.uuid4())
    attempt_doc = {
        "id": attempt_id,
        "quiz_id": quiz_id,
        "student_id": user_payload["user_id"],
        "tenant_id": user_payload["tenant_id"],
        "score": score_percentage,
        "passed": passed,
        "answers": graded_answers,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": datetime.now(timezone.utc).isoformat()
    }
    await db.quiz_attempts.insert_one(attempt_doc)
    
    return QuizAttempt(**{k: v for k, v in attempt_doc.items() if k != "_id"})

@api_router.get("/quizzes/{quiz_id}/attempts", response_model=List[QuizAttempt])
async def get_quiz_attempts(quiz_id: str, authorization: Optional[str] = Header(None)):
    """Get quiz attempts (for current student or all students if teacher/admin)"""
    user_payload = get_current_user_from_token(authorization)
    
    query = {"quiz_id": quiz_id}
    
    # Students can only see their own attempts
    if user_payload["role"] == UserRole.STUDENT.value:
        query["student_id"] = user_payload["user_id"]
    
    attempts = await db.quiz_attempts.find(query, {"_id": 0}).to_list(1000)
    return [QuizAttempt(**attempt) for attempt in attempts]

# ============================================================
# ENROLLMENT ROUTES
# ============================================================

@api_router.post("/enrollments", response_model=Enrollment)
async def create_enrollment(
    enrollment_data: EnrollmentCreate,
    authorization: Optional[str] = Header(None)
):
    """Enroll a student in a course"""
    user_payload = get_current_user_from_token(authorization)
    
    # Check if already enrolled
    existing = await db.enrollments.find_one({
        "course_id": enrollment_data.course_id,
        "student_id": enrollment_data.student_id
    })
    if existing:
        raise HTTPException(status_code=400, detail="Already enrolled")
    
    enrollment_id = str(uuid.uuid4())
    enrollment_doc = {
        "id": enrollment_id,
        "tenant_id": user_payload["tenant_id"],
        "course_id": enrollment_data.course_id,
        "student_id": enrollment_data.student_id,
        "enrolled_at": datetime.now(timezone.utc).isoformat(),
        "is_active": True
    }
    await db.enrollments.insert_one(enrollment_doc)
    
    return Enrollment(**{k: v for k, v in enrollment_doc.items() if k != "_id"})

@api_router.get("/enrollments/my-courses", response_model=List[Course])
async def get_my_enrolled_courses(authorization: Optional[str] = Header(None)):
    """Get courses the current user is enrolled in"""
    user_payload = get_current_user_from_token(authorization)
    
    enrollments = await db.enrollments.find({"student_id": user_payload["user_id"], "is_active": True}).to_list(1000)
    course_ids = [e["course_id"] for e in enrollments]
    
    courses = await db.courses.find({"id": {"$in": course_ids}}, {"_id": 0}).to_list(1000)
    return [Course(**course) for course in courses]

@api_router.get("/courses/{course_id}/students", response_model=List[UserResponse])
async def get_course_students(course_id: str, authorization: Optional[str] = Header(None)):
    """Get students enrolled in a course"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    enrollments = await db.enrollments.find({"course_id": course_id, "is_active": True}).to_list(1000)
    student_ids = [e["student_id"] for e in enrollments]
    
    students = await db.users.find({"id": {"$in": student_ids}}, {"_id": 0, "password": 0}).to_list(1000)
    return [UserResponse(**student) for student in students]

# ============================================================
# PROGRESS ROUTES
# ============================================================

@api_router.post("/progress")
async def update_progress(
    progress_data: ProgressUpdate,
    authorization: Optional[str] = Header(None)
):
    """Update lesson progress"""
    user_payload = get_current_user_from_token(authorization)
    
    # Get lesson to find module and course
    lesson = await db.lessons.find_one({"id": progress_data.lesson_id})
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    module = await db.modules.find_one({"id": lesson["module_id"]})
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    
    # Get enrollment
    enrollment = await db.enrollments.find_one({
        "course_id": module["course_id"],
        "student_id": user_payload["user_id"]
    })
    if not enrollment:
        raise HTTPException(status_code=404, detail="Not enrolled in this course")
    
    # Update or create progress
    existing_progress = await db.progress.find_one({
        "enrollment_id": enrollment["id"],
        "lesson_id": progress_data.lesson_id
    })
    
    if existing_progress:
        await db.progress.update_one(
            {"id": existing_progress["id"]},
            {"$set": {
                "completed": progress_data.completed,
                "completed_at": datetime.now(timezone.utc).isoformat() if progress_data.completed else None
            }}
        )
    else:
        progress_id = str(uuid.uuid4())
        progress_doc = {
            "id": progress_id,
            "enrollment_id": enrollment["id"],
            "lesson_id": progress_data.lesson_id,
            "completed": progress_data.completed,
            "completed_at": datetime.now(timezone.utc).isoformat() if progress_data.completed else None
        }
        await db.progress.insert_one(progress_doc)
    
    return {"message": "Progress updated"}

@api_router.get("/courses/{course_id}/my-progress")
async def get_my_course_progress(course_id: str, authorization: Optional[str] = Header(None)):
    """Get current user's progress in a course"""
    user_payload = get_current_user_from_token(authorization)
    
    # Get enrollment
    enrollment = await db.enrollments.find_one({
        "course_id": course_id,
        "student_id": user_payload["user_id"]
    })
    if not enrollment:
        return {"progress": [], "completion_percentage": 0}
    
    # Get all progress
    progress_list = await db.progress.find({"enrollment_id": enrollment["id"]}, {"_id": 0}).to_list(1000)
    
    # Calculate completion percentage
    modules = await db.modules.find({"course_id": course_id}).to_list(1000)
    all_lessons = []
    for module in modules:
        lessons = await db.lessons.find({"module_id": module["id"]}).to_list(1000)
        all_lessons.extend(lessons)
    
    total_lessons = len(all_lessons)
    completed_lessons = len([p for p in progress_list if p["completed"]])
    completion_percentage = (completed_lessons / total_lessons * 100) if total_lessons > 0 else 0
    
    return {
        "progress": [Progress(**p) for p in progress_list],
        "completion_percentage": completion_percentage,
        "total_lessons": total_lessons,
        "completed_lessons": completed_lessons
    }

# ============================================================
# FORUM ROUTES
# ============================================================

@api_router.post("/forums", response_model=Forum)
async def create_forum(forum_data: ForumCreate, authorization: Optional[str] = Header(None)):
    """Create a forum for a course"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    forum_id = str(uuid.uuid4())
    forum_doc = {
        "id": forum_id,
        "course_id": forum_data.course_id,
        "tenant_id": user_payload["tenant_id"],
        "title": forum_data.title,
        "description": forum_data.description,
        "created_by": user_payload["user_id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.forums.insert_one(forum_doc)
    
    return Forum(**{k: v for k, v in forum_doc.items() if k != "_id"})

@api_router.get("/courses/{course_id}/forums", response_model=List[Forum])
async def list_forums(course_id: str, authorization: Optional[str] = Header(None)):
    """List forums for a course"""
    user_payload = get_current_user_from_token(authorization)
    
    forums = await db.forums.find({"course_id": course_id}, {"_id": 0}).to_list(1000)
    return [Forum(**forum) for forum in forums]

@api_router.post("/forums/{forum_id}/posts", response_model=ForumPost)
async def create_forum_post(
    forum_id: str,
    post_data: ForumPostCreate,
    authorization: Optional[str] = Header(None)
):
    """Create a post in a forum"""
    user_payload = get_current_user_from_token(authorization)
    
    post_id = str(uuid.uuid4())
    post_doc = {
        "id": post_id,
        "forum_id": forum_id,
        "author_id": user_payload["user_id"],
        "content": post_data.content,
        "parent_post_id": post_data.parent_post_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.forum_posts.insert_one(post_doc)
    
    return ForumPost(**{k: v for k, v in post_doc.items() if k != "_id"})

@api_router.get("/forums/{forum_id}/posts", response_model=List[ForumPost])
async def list_forum_posts(forum_id: str, authorization: Optional[str] = Header(None)):
    """List posts in a forum"""
    user_payload = get_current_user_from_token(authorization)
    
    posts = await db.forum_posts.find({"forum_id": forum_id}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return [ForumPost(**post) for post in posts]

# ============================================================
# CERTIFICATE ROUTES
# ============================================================

@api_router.post("/courses/{course_id}/generate-certificate")
async def generate_certificate(course_id: str, authorization: Optional[str] = Header(None)):
    """Generate certificate for completed course"""
    user_payload = get_current_user_from_token(authorization)
    
    # Check if course is completed
    progress_data = await get_my_course_progress(course_id, authorization)
    if progress_data["completion_percentage"] < 100:
        raise HTTPException(status_code=400, detail="Course not completed")
    
    # Check if certificate already exists
    existing = await db.certificates.find_one({
        "course_id": course_id,
        "student_id": user_payload["user_id"]
    })
    if existing:
        return Certificate(**{k: v for k, v in existing.items() if k != "_id"})
    
    # Get course and user info
    course = await db.courses.find_one({"id": course_id})
    user = await db.users.find_one({"id": user_payload["user_id"]})
    
    student_name = f"{user['first_name']} {user['last_name']}"
    course_title = course["title"]
    completion_date = datetime.now(timezone.utc).strftime("%B %d, %Y")
    certificate_id = str(uuid.uuid4())
    
    # Generate PDF
    pdf_path = generate_certificate_pdf(student_name, course_title, completion_date, certificate_id)
    
    # Save certificate record
    certificate_doc = {
        "id": certificate_id,
        "tenant_id": user_payload["tenant_id"],
        "course_id": course_id,
        "student_id": user_payload["user_id"],
        "issue_date": datetime.now(timezone.utc).isoformat(),
        "certificate_url": f"/api/certificates/{certificate_id}.pdf"
    }
    await db.certificates.insert_one(certificate_doc)
    
    return Certificate(**{k: v for k, v in certificate_doc.items() if k != "_id"})

@api_router.get("/certificates/{certificate_id}.pdf")
async def get_certificate(certificate_id: str):
    """Get certificate PDF"""
    cert_path = Path(f"/tmp/certificates/{certificate_id}.pdf")
    if not cert_path.exists():
        raise HTTPException(status_code=404, detail="Certificate not found")
    
    return FileResponse(cert_path, media_type="application/pdf")

@api_router.get("/my-certificates", response_model=List[Certificate])
async def get_my_certificates(authorization: Optional[str] = Header(None)):
    """Get current user's certificates"""
    user_payload = get_current_user_from_token(authorization)
    
    certificates = await db.certificates.find({"student_id": user_payload["user_id"]}, {"_id": 0}).to_list(1000)
    return [Certificate(**cert) for cert in certificates]

# ============================================================
# AI ASSISTANT ROUTES
# ============================================================

@api_router.post("/ai/generate-content", response_model=AIContentResponse)
async def generate_ai_content(
    request_data: AIContentRequest,
    authorization: Optional[str] = Header(None)
):
    """Generate content using AI (Gemini)"""
    user_payload = get_current_user_from_token(authorization)
    require_role([UserRole.SCHOOL_ADMIN.value, UserRole.TEACHER.value])(user_payload)
    
    # Initialize Gemini chat
    api_key = os.getenv("EMERGENT_LLM_KEY")
    session_id = f"ai_assist_{user_payload['user_id']}_{datetime.now(timezone.utc).timestamp()}"
    
    system_message = f"You are an AI assistant helping teachers create educational content. Context type: {request_data.context_type}"
    
    chat = LlmChat(
        api_key=api_key,
        session_id=session_id,
        system_message=system_message
    ).with_model("gemini", "gemini-3-flash-preview")
    
    # Send message
    user_message = UserMessage(text=request_data.prompt)
    response = await chat.send_message(user_message)
    
    # Save chat history
    chat_id = str(uuid.uuid4())
    chat_doc = {
        "id": chat_id,
        "user_id": user_payload["user_id"],
        "tenant_id": user_payload["tenant_id"],
        "session_id": session_id,
        "prompt": request_data.prompt,
        "response": response,
        "context_type": request_data.context_type,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.ai_chat_history.insert_one(chat_doc)
    
    return AIContentResponse(content=response, suggestions=None)

# ============================================================
# Include router and middleware
# ============================================================

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

# Root route
@app.get("/")
async def root():
    return {"message": "EDHA LMS API - Learning Management System", "version": "1.0.0"}
