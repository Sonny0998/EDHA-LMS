import React, { useEffect, useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { coursesApi, enrollmentsApi } from '@/utils/api';
import { BookOpen, Users, Award, Plus, GraduationCap } from 'lucide-react';
import { toast } from 'sonner';

export const DashboardPage = () => {
  const { user, tenant } = useAuth();
  const navigate = useNavigate();
  const [courses, setCourses] = useState([]);
  const [enrolledCourses, setEnrolledCourses] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, [user]);

  const loadData = async () => {
    try {
      if (user?.role === 'student') {
        const response = await enrollmentsApi.getMyCourses();
        setEnrolledCourses(response.data);
      } else {
        const response = await coursesApi.list(false);
        setCourses(response.data);
      }
    } catch (error) {
      toast.error('Error al cargar datos');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const getRoleDisplay = (role) => {
    const roles = {
      super_admin: 'Super Administrador',
      school_admin: 'Administrador',
      teacher: 'Profesor',
      student: 'Estudiante'
    };
    return roles[role] || role;
  };

  const canCreateCourse = user?.role === 'school_admin' || user?.role === 'teacher';

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <div className="bg-white border-b">
        <div className="max-w-7xl mx-auto px-6 py-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-4xl font-bold tracking-tight" data-testid="dashboard-title">
                Bienvenido, {user?.first_name}
              </h1>
              <p className="text-muted-foreground mt-2">
                {getRoleDisplay(user?.role)} en {tenant?.school_name}
              </p>
            </div>
            {canCreateCourse && (
              <Button 
                onClick={() => navigate('/courses/create')}
                className="btn-primary"
                data-testid="create-course-btn"
              >
                <Plus className="w-4 h-4 mr-2" />
                Crear Curso
              </Button>
            )}
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-12">
        {/* Stats Cards */}
        <div className="grid md:grid-cols-3 gap-6 mb-12">
          <Card data-testid="stat-courses">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium">Cursos</CardTitle>
              <BookOpen className="w-4 h-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">
                {user?.role === 'student' ? enrolledCourses.length : courses.length}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                {user?.role === 'student' ? 'Cursos inscritos' : 'Cursos totales'}
              </p>
            </CardContent>
          </Card>

          <Card data-testid="stat-progress">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium">Progreso</CardTitle>
              <GraduationCap className="w-4 h-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">75%</div>
              <p className="text-xs text-muted-foreground mt-1">
                Promedio general
              </p>
            </CardContent>
          </Card>

          <Card data-testid="stat-certificates">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium">Certificados</CardTitle>
              <Award className="w-4 h-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">0</div>
              <p className="text-xs text-muted-foreground mt-1">
                Certificados obtenidos
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Courses Section */}
        <div>
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-2xl font-semibold">
              {user?.role === 'student' ? 'Mis Cursos' : 'Todos los Cursos'}
            </h2>
            <Button 
              variant="outline" 
              onClick={() => navigate('/courses')}
              data-testid="view-all-courses-btn"
            >
              Ver Todos
            </Button>
          </div>

          {loading ? (
            <div className="text-center py-12">
              <p className="text-muted-foreground">Cargando...</p>
            </div>
          ) : (
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
              {(user?.role === 'student' ? enrolledCourses : courses).slice(0, 6).map((course) => (
                <Card 
                  key={course.id} 
                  className="card-hover cursor-pointer"
                  onClick={() => navigate(`/courses/${course.id}`)}
                  data-testid={`course-card-${course.id}`}
                >
                  <div className="aspect-video bg-gradient-to-br from-blue-500 to-emerald-500 rounded-t-xl" />
                  <CardHeader>
                    <CardTitle className="text-lg">{course.title}</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="text-sm text-muted-foreground line-clamp-2">
                      {course.description}
                    </p>
                    <div className="mt-4 flex items-center gap-2 text-xs text-muted-foreground">
                      <Users className="w-4 h-4" />
                      <span>0 estudiantes</span>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}

          {(user?.role === 'student' ? enrolledCourses : courses).length === 0 && !loading && (
            <Card className="p-12 text-center">
              <BookOpen className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
              <h3 className="text-xl font-semibold mb-2">
                {user?.role === 'student' ? 'No estás inscrito en ningún curso' : 'No hay cursos aún'}
              </h3>
              <p className="text-muted-foreground mb-6">
                {user?.role === 'student' 
                  ? 'Explora los cursos disponibles y comienza a aprender' 
                  : 'Crea tu primer curso para comenzar'}
              </p>
              {canCreateCourse && (
                <Button onClick={() => navigate('/courses/create')}>
                  <Plus className="w-4 h-4 mr-2" />
                  Crear Primer Curso
                </Button>
              )}
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;
