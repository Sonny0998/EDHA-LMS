import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Button } from '@/components/ui/button';
import { BookOpen, Users, Award, Sparkles, GraduationCap, MessageSquare } from 'lucide-react';

export const LandingPage = () => {
  return (
    <div className="min-h-screen">
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-blue-50 via-white to-emerald-50 px-6 py-24 md:px-12 lg:px-24">
        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="max-w-7xl mx-auto"
        >
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            <div className="space-y-8">
              <div className="inline-block">
                <span className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-blue-100 text-blue-700 text-sm font-medium">
                  <Sparkles className="w-4 h-4" />
                  Plataforma Educativa Profesional
                </span>
              </div>
              
              <h1 className="text-5xl md:text-7xl font-bold tracking-tight leading-[1.1]">
                Transforma la
                <span className="bg-gradient-to-r from-blue-600 to-emerald-500 bg-clip-text text-transparent"> Educación </span>
                de tu Institución
              </h1>
              
              <p className="text-lg md:text-xl leading-relaxed text-muted-foreground">
                EDHA es una plataforma LMS completa tipo Moodle. Crea cursos, gestiona estudiantes, 
                administra exámenes y certifica logros. Todo lo que necesitas para llevar la educación al siguiente nivel.
              </p>
              
              <div className="flex flex-col sm:flex-row gap-4">
                <Link to="/signup">
                  <Button 
                    data-testid="get-started-btn"
                    size="lg" 
                    className="btn-primary w-full sm:w-auto"
                  >
                    Comenzar Ahora
                  </Button>
                </Link>
                <Link to="/login">
                  <Button 
                    data-testid="login-btn"
                    size="lg" 
                    variant="outline" 
                    className="btn-secondary w-full sm:w-auto"
                  >
                    Iniciar Sesión
                  </Button>
                </Link>
              </div>
            </div>
            
            <div className="relative hidden lg:block">
              <img 
                src="https://images.unsplash.com/photo-1741699427706-7bfb38c716d8?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjY2NzZ8MHwxfHNlYXJjaHwxfHx1bml2ZXJzaXR5JTIwc3R1ZGVudHMlMjBzdHVkeWluZyUyMGxhcHRvcCUyMGxpYnJhcnl8ZW58MHx8fHwxNzcxMTIwNjgyfDA&ixlib=rb-4.1.0&q=85"
                alt="Students learning"
                className="rounded-3xl shadow-2xl"
              />
            </div>
          </div>
        </motion.div>
      </section>

      {/* Features Section */}
      <section className="px-6 py-24 md:px-12 lg:px-24">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-4xl md:text-5xl font-semibold tracking-tight mb-4">
              Todo lo que necesitas en un solo lugar
            </h2>
            <p className="text-lg md:text-xl text-muted-foreground">
              Funcionalidades completas para una experiencia educativa excepcional
            </p>
          </div>
          
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
            {features.map((feature, idx) => (
              <motion.div
                key={idx}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: idx * 0.1 }}
                viewport={{ once: true }}
                className="group relative overflow-hidden rounded-3xl border bg-card p-8 hover:border-primary/50 transition-colors card-hover"
                data-testid={`feature-${idx}`}
              >
                <div className="mb-4 inline-flex p-3 rounded-xl bg-primary/10 text-primary">
                  {feature.icon}
                </div>
                <h3 className="text-2xl font-semibold mb-2">{feature.title}</h3>
                <p className="text-muted-foreground leading-relaxed">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing Section */}
      <section className="px-6 py-24 md:px-12 lg:px-24 bg-slate-50">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-4xl md:text-5xl font-semibold tracking-tight mb-4">
              Planes Simples y Transparentes
            </h2>
            <p className="text-lg md:text-xl text-muted-foreground">
              Elige el plan que mejor se adapte a tu institución
            </p>
          </div>
          
          <div className="grid md:grid-cols-2 gap-8 max-w-4xl mx-auto">
            {pricingPlans.map((plan, idx) => (
              <motion.div
                key={idx}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: idx * 0.1 }}
                viewport={{ once: true }}
                className="rounded-3xl border-2 bg-card p-8 shadow-lg card-hover"
                data-testid={`pricing-${plan.name.toLowerCase()}`}
              >
                <h3 className="text-2xl font-bold mb-2">{plan.name}</h3>
                <div className="mb-6">
                  <span className="text-5xl font-bold">${plan.price}</span>
                  <span className="text-muted-foreground">/{plan.period}</span>
                </div>
                <ul className="space-y-3 mb-8">
                  {plan.features.map((feature, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <span className="text-accent">✓</span>
                      <span>{feature}</span>
                    </li>
                  ))}
                </ul>
                <Link to="/signup">
                  <Button className="w-full btn-primary">
                    Comenzar {plan.name}
                  </Button>
                </Link>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="px-6 py-24 md:px-12 lg:px-24">
        <div className="max-w-4xl mx-auto text-center">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            viewport={{ once: true }}
            className="space-y-8"
          >
            <h2 className="text-4xl md:text-5xl font-bold tracking-tight">
              ¿Listo para revolucionar tu educación?
            </h2>
            <p className="text-lg md:text-xl text-muted-foreground">
              Únete a cientos de instituciones que ya confían en EDHA
            </p>
            <Link to="/signup">
              <Button size="lg" className="btn-primary">
                Crear mi Escuela Gratis
              </Button>
            </Link>
          </motion.div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t px-6 py-12 md:px-12 lg:px-24">
        <div className="max-w-7xl mx-auto text-center text-sm text-muted-foreground">
          <p>© 2024 EDHA - Ada Organization. Todos los derechos reservados.</p>
        </div>
      </footer>
    </div>
  );
};

const features = [
  {
    icon: <BookOpen className="w-6 h-6" />,
    title: "Cursos Ilimitados",
    description: "Crea y gestiona tantos cursos como necesites. Organiza contenido en módulos y lecciones."
  },
  {
    icon: <Users className="w-6 h-6" />,
    title: "Gestión de Usuarios",
    description: "Administra estudiantes, profesores y personal. Roles y permisos personalizados."
  },
  {
    icon: <GraduationCap className="w-6 h-6" />,
    title: "Exámenes Inteligentes",
    description: "Crea quizzes con calificación automática. Seguimiento de rendimiento en tiempo real."
  },
  {
    icon: <MessageSquare className="w-6 h-6" />,
    title: "Foros de Discusión",
    description: "Facilita la comunicación entre estudiantes y profesores con foros integrados."
  },
  {
    icon: <Award className="w-6 h-6" />,
    title: "Certificados",
    description: "Genera certificados automáticos al completar cursos exitosamente."
  },
  {
    icon: <Sparkles className="w-6 h-6" />,
    title: "Asistente IA",
    description: "Genera contenido educativo con inteligencia artificial integrada."
  }
];

const pricingPlans = [
  {
    name: "Mensual",
    price: 29,
    period: "mes",
    features: [
      "Cursos ilimitados",
      "Estudiantes ilimitados",
      "Exámenes y certificados",
      "Foros de discusión",
      "Asistente IA",
      "Soporte prioritario"
    ]
  },
  {
    name: "Anual",
    price: 290,
    period: "año",
    features: [
      "Todo en plan mensual",
      "2 meses gratis",
      "Soporte VIP",
      "Personalización avanzada",
      "Integraciones premium",
      "Backups automáticos"
    ]
  }
];

export default LandingPage;
