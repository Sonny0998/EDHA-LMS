import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card';
import { toast } from 'sonner';
import { Loader2 } from 'lucide-react';

export const SignupPage = () => {
  const navigate = useNavigate();
  const { signup } = useAuth();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    school_name: '',
    tenant_slug: '',
    admin_email: '',
    admin_password: '',
    admin_first_name: '',
    admin_last_name: ''
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    const result = await signup(formData);
    
    if (result.success) {
      toast.success('¡Escuela creada exitosamente! Bienvenido a EDHA');
      navigate('/dashboard');
    } else {
      toast.error(result.error || 'Error al crear la escuela');
    }
    
    setLoading(false);
  };

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSlugChange = (e) => {
    // Auto-generate slug from school name if user changes school name
    if (e.target.name === 'school_name') {
      const slug = e.target.value.toLowerCase().replace(/[^a-z0-9]/g, '-').replace(/-+/g, '-');
      setFormData({ ...formData, school_name: e.target.value, tenant_slug: slug });
    } else {
      handleChange(e);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-white to-emerald-50 px-4 py-12">
      <Card className="w-full max-w-2xl">
        <CardHeader className="space-y-1">
          <CardTitle className="text-3xl font-bold text-center">Crea tu Escuela</CardTitle>
          <CardDescription className="text-center">
            Completa el formulario para crear tu plataforma educativa
          </CardDescription>
        </CardHeader>
        <form onSubmit={handleSubmit}>
          <CardContent className="space-y-6">
            <div className="grid md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="school_name">Nombre de la Escuela</Label>
                <Input
                  id="school_name"
                  name="school_name"
                  placeholder="Universidad Demo"
                  value={formData.school_name}
                  onChange={handleSlugChange}
                  required
                  data-testid="signup-school-name-input"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="tenant_slug">Identificador Único (slug)</Label>
                <Input
                  id="tenant_slug"
                  name="tenant_slug"
                  placeholder="universidad-demo"
                  value={formData.tenant_slug}
                  onChange={handleChange}
                  required
                  data-testid="signup-tenant-slug-input"
                />
              </div>
            </div>

            <div className="border-t pt-4">
              <h3 className="font-semibold mb-4">Datos del Administrador</h3>
              <div className="grid md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="admin_first_name">Nombre</Label>
                  <Input
                    id="admin_first_name"
                    name="admin_first_name"
                    placeholder="Juan"
                    value={formData.admin_first_name}
                    onChange={handleChange}
                    required
                    data-testid="signup-first-name-input"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="admin_last_name">Apellido</Label>
                  <Input
                    id="admin_last_name"
                    name="admin_last_name"
                    placeholder="Pérez"
                    value={formData.admin_last_name}
                    onChange={handleChange}
                    required
                    data-testid="signup-last-name-input"
                  />
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-4 mt-4">
                <div className="space-y-2">
                  <Label htmlFor="admin_email">Email</Label>
                  <Input
                    id="admin_email"
                    name="admin_email"
                    type="email"
                    placeholder="admin@escuela.com"
                    value={formData.admin_email}
                    onChange={handleChange}
                    required
                    data-testid="signup-email-input"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="admin_password">Contraseña</Label>
                  <Input
                    id="admin_password"
                    name="admin_password"
                    type="password"
                    placeholder="••••••••"
                    value={formData.admin_password}
                    onChange={handleChange}
                    required
                    minLength={8}
                    data-testid="signup-password-input"
                  />
                </div>
              </div>
            </div>
          </CardContent>
          <CardFooter className="flex flex-col space-y-4">
            <Button 
              type="submit" 
              className="w-full" 
              disabled={loading}
              data-testid="signup-submit-btn"
            >
              {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Crear Mi Escuela
            </Button>
            <div className="text-sm text-center text-muted-foreground">
              ¿Ya tienes cuenta?{' '}
              <Link to="/login" className="text-primary hover:underline">
                Inicia sesión aquí
              </Link>
            </div>
          </CardFooter>
        </form>
      </Card>
    </div>
  );
};

export default SignupPage;
