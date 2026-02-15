# EDHA LMS - Learning Management System
## Product Requirements Document (PRD)

### Visión General
EDHA es una plataforma LMS (Learning Management System) completa tipo Moodle, diseñada para instituciones educativas. Permite a las escuelas crear su propia plataforma educativa con funcionalidades completas de gestión de cursos, estudiantes, evaluaciones y certificaciones.

### Organización
**Propietario:** Ada Organization  
**Nombre del Proyecto:** EDHA LMS  
**Stack Tecnológico:**
- Backend: FastAPI + MongoDB
- Frontend: React + Shadcn UI + TailwindCSS
- Pagos: Stripe (emergentintegrations)
- IA: Gemini 3 Flash (emergentintegrations)

---

## Características Principales Implementadas

### 1. Sistema Multi-Tenant (SaaS)
- ✅ Cada escuela tiene su propio espacio aislado (tenant)
- ✅ Slug único por escuela para identificación
- ✅ Datos completamente separados entre escuelas
- ✅ Subscripciones independientes por escuela

### 2. Autenticación y Gestión de Usuarios
- ✅ Sistema JWT para autenticación
- ✅ 4 roles de usuario:
  - **Super Admin**: Control total del sistema
  - **School Admin**: Administrador de escuela
  - **Teacher**: Profesor que crea cursos
  - **Student**: Estudiante que toma cursos
- ✅ Registro de escuelas con creación automática de admin
- ✅ Login/Logout funcional
- ✅ Gestión de usuarios por escuela

### 3. Gestión de Cursos
- ✅ Crear, editar, eliminar cursos
- ✅ Publicar/despublicar cursos
- ✅ Organización en módulos y lecciones
- ✅ Thumbnails para cursos
- ✅ Sistema de inscripción de estudiantes

#### Estructura de Contenido:
```
Curso
  └─ Módulos (con orden)
      └─ Lecciones (con orden)
          ├─ Tipo: Texto, Video, Archivo
          └─ Contenido según tipo
```

### 4. Sistema de Evaluación
- ✅ Creación de quizzes/exámenes
- ✅ 3 tipos de preguntas:
  - Opción múltiple
  - Verdadero/Falso
  - Respuesta corta
- ✅ Calificación automática
- ✅ Puntaje mínimo para aprobar (passing score)
- ✅ Límite de tiempo opcional
- ✅ Historial de intentos por estudiante

### 5. Seguimiento de Progreso
- ✅ Marcado de lecciones completadas
- ✅ Porcentaje de completitud por curso
- ✅ Dashboard con estadísticas
- ✅ Visualización de progreso por estudiante

### 6. Foros de Discusión
- ✅ Foros por curso
- ✅ Posts y respuestas (threading)
- ✅ Participación de estudiantes y profesores
- ✅ Timestamps y organización cronológica

### 7. Sistema de Certificados
- ✅ Generación automática al completar curso (100%)
- ✅ PDFs descargables con:
  - Nombre del estudiante
  - Título del curso
  - Fecha de completitud
  - ID único de certificado
- ✅ Repositorio de certificados por usuario

### 8. Asistente IA (Gemini 3)
- ✅ Generación de contenido educativo
- ✅ Ayuda a profesores a crear:
  - Descripciones de cursos
  - Contenido de lecciones
  - Preguntas de exámenes
- ✅ Historial de conversaciones guardado

### 9. Sistema de Pagos (Stripe)
- ✅ Integración con Stripe Checkout
- ✅ 2 planes de suscripción:
  - **Mensual**: $29/mes
  - **Anual**: $290/año (2 meses gratis)
- ✅ Período de prueba (trialing)
- ✅ Gestión de transacciones
- ✅ Webhooks para actualización de estado
- ✅ Polling de estado de pago en frontend

### 10. Subida de Archivos
- ✅ Upload de archivos para lecciones
- ✅ Thumbnails de cursos
- ✅ Almacenamiento temporal en /tmp/uploads
- ✅ Servidor de archivos estático

---

## Arquitectura del Sistema

### Backend (FastAPI)
**Puerto:** 8001  
**Prefijo API:** /api

#### Endpoints Principales:

**Autenticación (`/api/auth/*`)**
- POST /auth/signup-school - Crear escuela nueva
- POST /auth/login - Login usuario
- GET /auth/me - Usuario actual

**Tenants (`/api/tenants/*`)**
- GET /tenants/{id} - Info de escuela

**Usuarios (`/api/users/*`)**
- POST /users - Crear usuario
- GET /users - Listar usuarios (con filtros)

**Cursos (`/api/courses/*`)**
- POST /courses - Crear curso
- GET /courses - Listar cursos
- GET /courses/{id} - Obtener curso
- PUT /courses/{id} - Actualizar curso
- DELETE /courses/{id} - Eliminar curso
- GET /courses/{id}/students - Estudiantes del curso
- GET /courses/{id}/my-progress - Mi progreso

**Módulos (`/api/modules/*` y `/api/courses/{id}/modules`)**
- POST /courses/{id}/modules - Crear módulo
- PUT /modules/{id} - Actualizar módulo
- DELETE /modules/{id} - Eliminar módulo

**Lecciones (`/api/lessons/*` y `/api/modules/{id}/lessons`)**
- POST /modules/{id}/lessons - Crear lección
- GET /modules/{id}/lessons - Listar lecciones
- GET /lessons/{id} - Obtener lección
- PUT /lessons/{id} - Actualizar lección
- DELETE /lessons/{id} - Eliminar lección

**Quizzes (`/api/quizzes/*` y `/api/courses/{id}/quizzes`)**
- POST /courses/{id}/quizzes - Crear quiz
- GET /quizzes/{id} - Obtener quiz
- GET /quizzes/{id}/questions - Preguntas del quiz
- POST /quizzes/{id}/submit - Enviar respuestas
- GET /quizzes/{id}/attempts - Intentos del quiz

**Inscripciones (`/api/enrollments/*`)**
- POST /enrollments - Inscribir estudiante
- GET /enrollments/my-courses - Mis cursos

**Progreso (`/api/progress`)**
- POST /progress - Actualizar progreso de lección

**Foros (`/api/forums/*`)**
- POST /forums - Crear foro
- GET /courses/{id}/forums - Foros del curso
- POST /forums/{id}/posts - Crear post
- GET /forums/{id}/posts - Posts del foro

**Certificados (`/api/certificates/*`)**
- POST /courses/{id}/generate-certificate - Generar certificado
- GET /certificates/{id}.pdf - Descargar PDF
- GET /my-certificates - Mis certificados

**IA (`/api/ai/*`)**
- POST /ai/generate-content - Generar contenido con IA

**Pagos (`/api/payments/*`)**
- POST /payments/create-checkout - Crear sesión de pago
- GET /payments/checkout-status/{session_id} - Estado del pago
- POST /payments/webhook/stripe - Webhook de Stripe

**Archivos (`/api/upload` y `/api/files/*`)**
- POST /upload - Subir archivo
- GET /files/{filename} - Descargar archivo

**Suscripciones (`/api/subscriptions/*`)**
- GET /subscriptions/my-subscription - Mi suscripción

### Frontend (React)
**Puerto:** 3000  
**Framework:** React 19 con React Router

#### Páginas Implementadas:

**Públicas:**
- `/` - Landing page con hero, features, pricing
- `/login` - Página de login
- `/signup` - Registro de escuela

**Protegidas (requieren autenticación):**
- `/dashboard` - Dashboard principal con estadísticas
- `/courses` - Lista de cursos (placeholder)
- `/courses/:id` - Vista de curso individual (placeholder)
- `/courses/create` - Crear curso (placeholder)
- `/my-progress` - Progreso del estudiante (placeholder)
- `/users` - Gestión de usuarios (placeholder)
- `/profile` - Perfil de usuario (placeholder)
- `/certificates` - Mis certificados (placeholder)
- `/settings` - Configuración (placeholder)

#### Componentes:
- **Navigation** - Barra de navegación con menú de usuario
- **AuthContext** - Contexto de autenticación global
- **ProtectedRoute** - HOC para rutas protegidas
- **PublicRoute** - HOC para rutas públicas (redirige si está autenticado)

---

## Modelos de Datos (MongoDB)

### Colecciones:

1. **tenants** - Escuelas/Organizaciones
2. **users** - Usuarios del sistema
3. **subscriptions** - Suscripciones de escuelas
4. **payment_transactions** - Transacciones de pago
5. **courses** - Cursos
6. **modules** - Módulos de cursos
7. **lessons** - Lecciones
8. **quizzes** - Exámenes/Quizzes
9. **questions** - Preguntas de exámenes
10. **quiz_attempts** - Intentos de exámenes
11. **enrollments** - Inscripciones estudiante-curso
12. **progress** - Progreso de lecciones
13. **forums** - Foros de discusión
14. **forum_posts** - Posts en foros
15. **certificates** - Certificados generados
16. **ai_chat_history** - Historial de chat con IA

---

## Integraciones

### Stripe (Pagos)
- **Librería:** emergentintegrations.payments.stripe
- **API Key:** sk_test_emergent (test mode)
- **Flujo:**
  1. Usuario selecciona plan
  2. Backend crea checkout session
  3. Usuario redirigido a Stripe
  4. Webhook actualiza estado de pago
  5. Frontend hace polling para confirmar

### Gemini 3 Flash (IA)
- **Librería:** emergentintegrations.llm.chat
- **API Key:** EMERGENT_LLM_KEY (Universal Key)
- **Modelo:** gemini-3-flash-preview
- **Uso:** Generación de contenido educativo para profesores

---

## Seguridad

- ✅ JWT con expiración de 7 días
- ✅ Passwords hasheados con bcrypt
- ✅ Validación de roles en endpoints
- ✅ Multi-tenant isolation (cada escuela solo ve sus datos)
- ✅ Validación de tokens en todas las rutas protegidas
- ✅ CORS configurado correctamente

---

## Estado del Proyecto

### ✅ Completado y Funcional:
1. Backend API completo (100% funcional según tests)
2. Sistema de autenticación
3. Gestión de cursos, módulos y lecciones
4. Sistema de quizzes con calificación automática
5. Tracking de progreso
6. Foros de discusión
7. Generación de certificados PDF
8. Integración con Stripe
9. Asistente IA con Gemini
10. Frontend base con Landing, Login, Signup y Dashboard

### 🚧 Por Completar (Placeholders):
1. Página completa de listado de cursos
2. Vista detallada de curso con módulos y lecciones
3. Interfaz para crear/editar cursos
4. Visor de lecciones (texto, video, archivos)
5. Interfaz para tomar quizzes
6. Página de progreso del estudiante
7. Gestión de usuarios (CRUD)
8. Interfaz de foros
9. Página de configuración de escuela
10. Gestión de suscripción y pagos en UI

---

## Próximos Pasos Recomendados

### Fase 1: Completar UI de Cursos
1. Crear página de listado de cursos con filtros
2. Vista detallada de curso con tabs (Contenido, Estudiantes, Configuración)
3. Formulario de creación/edición de cursos
4. Interfaz para agregar módulos y lecciones
5. Visor de lecciones con navegación secuencial

### Fase 2: Interfaz de Evaluación
1. Formulario para crear quizzes
2. Interfaz para tomar exámenes
3. Visualización de resultados y retroalimentación
4. Dashboard de calificaciones para profesores

### Fase 3: Mejorar Experiencia de Usuario
1. Página de progreso con gráficos
2. Interfaz de foros con threads
3. Notificaciones en tiempo real
4. Chat entre usuarios
5. Mejoras de accesibilidad

### Fase 4: Funcionalidades Avanzadas
1. Videollamadas integradas (para clases en vivo)
2. Calendario de eventos
3. Tareas y entregas
4. Sistema de calificaciones manual
5. Reportes y analytics avanzados
6. Exportación de datos
7. Personalización de branding por escuela
8. App móvil (React Native)

---

## Mejoras Sugeridas

### Rendimiento:
- Implementar caché con Redis
- Paginación en listados grandes
- Optimización de queries MongoDB
- CDN para archivos estáticos

### UX/UI:
- Modo oscuro completo
- Animaciones más fluidas con Framer Motion
- Skeleton loaders
- Toast notifications mejoradas
- Tour guiado para nuevos usuarios

### Funcionalidad:
- Importación masiva de estudiantes (CSV)
- Templates de cursos
- Biblioteca de recursos compartidos
- Gamificación (badges, puntos, leaderboards)
- Integración con Google Classroom
- SSO con Google/Microsoft

### DevOps:
- Docker containerization
- CI/CD pipeline
- Monitoring con Sentry
- Logs estructurados
- Backups automáticos de MongoDB
- Escalado horizontal

---

## Contacto y Soporte

**Organización:** Ada  
**Plataforma:** EDHA LMS  
**Versión:** 1.0.0  
**Fecha de Creación:** Febrero 2024  

**Stack Completo:**
- Backend: FastAPI 0.110.1 + Motor (MongoDB async) + emergentintegrations
- Frontend: React 19 + Shadcn UI + TailwindCSS + Framer Motion
- Base de datos: MongoDB
- Pagos: Stripe
- IA: Gemini 3 Flash

---

## Conclusión

EDHA LMS es una plataforma educativa robusta y escalable, con un backend completamente funcional y un frontend base listo para expandirse. El sistema está diseñado con arquitectura multi-tenant, lo que permite a múltiples escuelas usar la plataforma de forma independiente, cada una con su propia suscripción y datos aislados.

La integración con Stripe permite monetización inmediata, y el asistente de IA con Gemini facilita la creación de contenido educativo de calidad.

**Estado Actual:** Backend production-ready, Frontend en desarrollo activo
**Próximo Milestone:** Completar interfaces de gestión de cursos y evaluaciones
