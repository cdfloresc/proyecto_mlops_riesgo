"use client";

import { useState, FormEvent } from "react";

// Estructura de tipos para el formulario del estudiante
interface StudentFormData {
  Age: string;
  Gender: string;
  Ethnicity: string;
  ParentalEducation: string;
  StudyTimeWeekly: string;
  Absences: string;
  Tutoring: string;
  ParentalSupport: string;
  Extracurricular: string;
  Sports: string;
  Music: string;
  Volunteering: string;
}

// Estructura de la respuesta de predicción del backend
interface PredictionResponse {
  prediction: number;
  risk_label: string;
  student_details?: {
    Absences: number;
    StudyTimeWeekly: number;
    ParentalSupport: number;
  };
}

export default function Home() {
  // Estado inicial del formulario con valores por defecto típicos
  const [formData, setFormData] = useState<StudentFormData>({
    Age: "17",
    Gender: "0",
    Ethnicity: "0",
    ParentalEducation: "2",
    StudyTimeWeekly: "12.5",
    Absences: "5",
    Tutoring: "0",
    ParentalSupport: "3",
    Extracurricular: "0",
    Sports: "0",
    Music: "0",
    Volunteering: "0",
  });

  const [loading, setLoading] = useState<boolean>(false);
  const [prediction, setPrediction] = useState<PredictionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Manejo de cambios en los inputs
  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  // Envío del formulario
  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setPrediction(null);

    // Conversión de tipos estricta para cumplir con el esquema Pydantic (FastAPI)
    const payload = {
      Age: parseInt(formData.Age, 10),
      Gender: parseInt(formData.Gender, 10),
      Ethnicity: parseInt(formData.Ethnicity, 10),
      ParentalEducation: parseInt(formData.ParentalEducation, 10),
      StudyTimeWeekly: parseFloat(formData.StudyTimeWeekly),
      Absences: parseInt(formData.Absences, 10),
      Tutoring: parseInt(formData.Tutoring, 10),
      ParentalSupport: parseInt(formData.ParentalSupport, 10),
      Extracurricular: parseInt(formData.Extracurricular, 10),
      Sports: parseInt(formData.Sports, 10),
      Music: parseInt(formData.Music, 10),
      Volunteering: parseInt(formData.Volunteering, 10),
    };

    const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1/predict";

    try {
      const response = await fetch(apiUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(
          errorData.detail || `Error en la predicción (Status: ${response.status})`
        );
      }

      const data: PredictionResponse = await response.json();
      setPrediction(data);
    } catch (err: any) {
      console.error("Error al conectar con la API:", err);
      setError(
        err.message || "No se pudo establecer conexión con el servidor del backend. Asegúrate de tener FastAPI activo."
      );
    } finally {
      setLoading(false);
    }
  };

  // Carga de un caso de ejemplo extremo de prueba (Riesgo Alto)
  const loadHighRiskExample = () => {
    setFormData({
      Age: "16",
      Gender: "1",
      Ethnicity: "1",
      ParentalEducation: "1",
      StudyTimeWeekly: "1.5", // Muy pocas horas de estudio
      Absences: "24",        // Muchas ausencias
      Tutoring: "0",
      ParentalSupport: "1",  // Bajo apoyo parental
      Extracurricular: "0",
      Sports: "0",
      Music: "0",
      Volunteering: "0",
    });
  };

  // Carga de un caso de ejemplo extremo de prueba (Riesgo Bajo)
  const loadLowRiskExample = () => {
    setFormData({
      Age: "18",
      Gender: "0",
      Ethnicity: "0",
      ParentalEducation: "4",
      StudyTimeWeekly: "22.5", // Muchas horas de estudio
      Absences: "0",         // Cero inasistencias
      Tutoring: "1",         // Participa en tutorías
      ParentalSupport: "4",  // Apoyo muy alto
      Extracurricular: "1",
      Sports: "1",
      Music: "1",
      Volunteering: "1",
    });
  };

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 flex flex-col font-sans selection:bg-indigo-500 selection:text-white">
      {/* HEADER PRINCIPAL */}
      <header className="border-b border-zinc-900 bg-zinc-950/80 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="h-9 w-9 rounded-lg bg-gradient-to-tr from-indigo-500 to-violet-500 flex items-center justify-center shadow-lg shadow-indigo-500/20">
              <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
              </svg>
            </div>
            <div>
              <h1 className="text-lg font-bold bg-gradient-to-r from-white via-zinc-200 to-zinc-400 bg-clip-text text-transparent">
                RiesgoEstudiantil
              </h1>
              <p className="text-[10px] text-zinc-500 font-mono tracking-wider">PLATAFORMA MLOPS EN PRODUCCIÓN</p>
            </div>
          </div>
          <div className="flex items-center space-x-3">
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 animate-pulse">
              ● API Online
            </span>
            <span className="text-xs bg-zinc-900 border border-zinc-800 text-zinc-400 px-3 py-1 rounded-md font-mono">
              Model v1.0
            </span>
          </div>
        </div>
      </header>

      {/* CONTENIDO PRINCIPAL */}
      <main className="flex-1 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 w-full">
        {/* Banner de Presentación */}
        <div className="mb-8 p-6 rounded-2xl bg-gradient-to-r from-zinc-900 via-zinc-900 to-indigo-950/20 border border-zinc-900 relative overflow-hidden">
          <div className="absolute right-0 top-0 h-full w-1/3 bg-radial-gradient from-indigo-500/10 to-transparent pointer-events-none" />
          <div className="relative z-10 max-w-3xl">
            <h2 className="text-3xl font-extrabold text-white tracking-tight sm:text-4xl mb-2">
              Predicción Temprana de Riesgo Académico
            </h2>
            <p className="text-zinc-400 text-base leading-relaxed">
              Sistema inteligente de soporte de decisiones escolares. Introduce los indicadores demográficos, conductuales y sociofamiliares del estudiante para evaluar de forma instantánea el nivel de riesgo analítico y programar tutorías prioritarias.
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              <button 
                type="button"
                onClick={loadLowRiskExample}
                className="text-xs bg-zinc-800/80 hover:bg-zinc-800 text-zinc-300 hover:text-white px-3 py-1.5 rounded-lg border border-zinc-700 transition duration-150"
              >
                Cargar Ejemplo: Riesgo Bajo (A/B)
              </button>
              <button 
                type="button"
                onClick={loadHighRiskExample}
                className="text-xs bg-zinc-800/80 hover:bg-zinc-800 text-zinc-300 hover:text-white px-3 py-1.5 rounded-lg border border-zinc-700 transition duration-150"
              >
                Cargar Ejemplo: Riesgo Alto (D/F)
              </button>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* COLUMNA FORMULARIO (2 tercios) */}
          <div className="lg:col-span-2">
            <form onSubmit={handleSubmit} className="space-y-6">
              
              {/* SECCIÓN 1: DEMOGRAFÍA */}
              <div className="bg-zinc-900/60 backdrop-blur-sm border border-zinc-900 rounded-xl p-6 shadow-xl relative">
                <div className="flex items-center space-x-2.5 mb-5 pb-3 border-b border-zinc-800/50">
                  <div className="p-1.5 bg-indigo-500/10 rounded-lg text-indigo-400">
                    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                    </svg>
                  </div>
                  <h3 className="text-md font-bold text-white">Variables Demográficas</h3>
                </div>
                
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  {/* Edad */}
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Edad</label>
                    <input 
                      type="number" 
                      name="Age" 
                      value={formData.Age} 
                      onChange={handleChange}
                      min="15" 
                      max="20" 
                      required 
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2.5 text-zinc-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition duration-150"
                    />
                    <p className="text-[10px] text-zinc-500 mt-1">Rango aceptado: 15 a 20 años</p>
                  </div>

                  {/* Género */}
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Género</label>
                    <select 
                      name="Gender" 
                      value={formData.Gender} 
                      onChange={handleChange}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2.5 text-zinc-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition duration-150"
                    >
                      <option value="0">Femenino</option>
                      <option value="1">Masculino</option>
                    </select>
                  </div>

                  {/* Etnicidad */}
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Etnicidad</label>
                    <select 
                      name="Ethnicity" 
                      value={formData.Ethnicity} 
                      onChange={handleChange}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2.5 text-zinc-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition duration-150"
                    >
                      <option value="0">Caucásico</option>
                      <option value="1">Afroamericano</option>
                      <option value="2">Asiático</option>
                      <option value="3">Otro</option>
                    </select>
                  </div>
                </div>
              </div>

              {/* SECCIÓN 2: HÁBITOS DE ESTUDIO */}
              <div className="bg-zinc-900/60 backdrop-blur-sm border border-zinc-900 rounded-xl p-6 shadow-xl relative">
                <div className="flex items-center space-x-2.5 mb-5 pb-3 border-b border-zinc-800/50">
                  <div className="p-1.5 bg-indigo-500/10 rounded-lg text-indigo-400">
                    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
                    </svg>
                  </div>
                  <h3 className="text-md font-bold text-white">Rendimiento y Hábitos Conductuales</h3>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  {/* Tiempo de estudio semanal */}
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Estudio Semanal (Horas)</label>
                    <input 
                      type="number" 
                      step="0.1"
                      name="StudyTimeWeekly" 
                      value={formData.StudyTimeWeekly} 
                      onChange={handleChange}
                      min="0" 
                      max="30" 
                      required 
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2.5 text-zinc-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition duration-150"
                    />
                    <p className="text-[10px] text-zinc-500 mt-1">Horas dedicadas a estudiar (0-30)</p>
                  </div>

                  {/* Ausencias */}
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Ausencias (Faltas)</label>
                    <input 
                      type="number" 
                      name="Absences" 
                      value={formData.Absences} 
                      onChange={handleChange}
                      min="0" 
                      max="30" 
                      required 
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2.5 text-zinc-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition duration-150"
                    />
                    <p className="text-[10px] text-zinc-500 mt-1">Número de inasistencias (0-30)</p>
                  </div>

                  {/* Tutorías */}
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Tutorías Adicionales</label>
                    <select 
                      name="Tutoring" 
                      value={formData.Tutoring} 
                      onChange={handleChange}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2.5 text-zinc-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition duration-150"
                    >
                      <option value="0">No asiste</option>
                      <option value="1">Sí asiste</option>
                    </select>
                  </div>
                </div>
              </div>

              {/* SECCIÓN 3: ENTORNO Y EXTRACURRICULARES */}
              <div className="bg-zinc-900/60 backdrop-blur-sm border border-zinc-900 rounded-xl p-6 shadow-xl relative">
                <div className="flex items-center space-x-2.5 mb-5 pb-3 border-b border-zinc-800/50">
                  <div className="p-1.5 bg-indigo-500/10 rounded-lg text-indigo-400">
                    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                    </svg>
                  </div>
                  <h3 className="text-md font-bold text-white">Apoyo Familiar y Co-curriculares</h3>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                  {/* Apoyo Parental */}
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Apoyo Parental</label>
                    <select 
                      name="ParentalSupport" 
                      value={formData.ParentalSupport} 
                      onChange={handleChange}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2.5 text-zinc-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition duration-150"
                    >
                      <option value="0">Ninguno</option>
                      <option value="1">Bajo</option>
                      <option value="2">Moderado</option>
                      <option value="3">Alto</option>
                      <option value="4">Muy Alto</option>
                    </select>
                  </div>

                  {/* Nivel de educación de los padres */}
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Educación de Padres</label>
                    <select 
                      name="ParentalEducation" 
                      value={formData.ParentalEducation} 
                      onChange={handleChange}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2.5 text-zinc-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition duration-150"
                    >
                      <option value="0">Ninguna</option>
                      <option value="1">Básica/Primaria</option>
                      <option value="2">Secundaria</option>
                      <option value="3">Técnica/Universitaria Incompleta</option>
                      <option value="4">Universitaria Completa o Posgrado</option>
                    </select>
                  </div>

                  {/* Extracurriculares */}
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Extracurriculares</label>
                    <select 
                      name="Extracurricular" 
                      value={formData.Extracurricular} 
                      onChange={handleChange}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2.5 text-zinc-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition duration-150"
                    >
                      <option value="0">No participa</option>
                      <option value="1">Sí participa</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  {/* Deportes */}
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Deportes Escolares</label>
                    <select 
                      name="Sports" 
                      value={formData.Sports} 
                      onChange={handleChange}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2.5 text-zinc-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition duration-150"
                    >
                      <option value="0">No participa</option>
                      <option value="1">Sí participa</option>
                    </select>
                  </div>

                  {/* Música */}
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Educación Musical</label>
                    <select 
                      name="Music" 
                      value={formData.Music} 
                      onChange={handleChange}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2.5 text-zinc-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition duration-150"
                    >
                      <option value="0">No participa</option>
                      <option value="1">Sí participa</option>
                    </select>
                  </div>

                  {/* Voluntariado */}
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Voluntariado</label>
                    <select 
                      name="Volunteering" 
                      value={formData.Volunteering} 
                      onChange={handleChange}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2.5 text-zinc-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition duration-150"
                    >
                      <option value="0">No participa</option>
                      <option value="1">Sí participa</option>
                    </select>
                  </div>
                </div>
              </div>

              {/* Botón de Submit */}
              <div className="flex justify-end">
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full sm:w-auto px-8 py-3.5 rounded-lg text-white font-bold bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500 hover:from-indigo-600 hover:via-purple-600 hover:to-pink-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 focus:ring-offset-zinc-950 shadow-lg shadow-indigo-500/20 hover:shadow-indigo-500/30 transition duration-150 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2"
                >
                  {loading ? (
                    <>
                      <svg className="animate-spin h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                      </svg>
                      <span>Evaluando Indicadores...</span>
                    </>
                  ) : (
                    <>
                      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
                      </svg>
                      <span>Predecir Riesgo Académico</span>
                    </>
                  )}
                </button>
              </div>

            </form>
          </div>

          {/* COLUMNA PANEL DE RESULTADOS (1 tercio) */}
          <div className="space-y-6">
            <div className="bg-zinc-900/60 backdrop-blur-sm border border-zinc-900 rounded-xl p-6 shadow-xl sticky top-24 min-h-[400px] flex flex-col justify-between">
              <div>
                <h3 className="text-lg font-bold text-white mb-4 pb-3 border-b border-zinc-800/50">
                  Panel de Resultados
                </h3>

                {/* CASO: ESTADO INICIAL */}
                {!loading && !prediction && !error && (
                  <div className="text-center py-12 flex flex-col items-center justify-center h-full">
                    <div className="p-4 bg-zinc-950 border border-zinc-800 rounded-2xl text-zinc-600 mb-4">
                      <svg className="w-12 h-12" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                      </svg>
                    </div>
                    <h4 className="text-sm font-semibold text-zinc-400 mb-1">Esperando Datos de Entrada</h4>
                    <p className="text-xs text-zinc-500 max-w-[200px] mx-auto leading-relaxed">
                      Completa los indicadores y presiona el botón para realizar la inferencia analítica.
                    </p>
                  </div>
                )}

                {/* CASO: CARGANDO */}
                {loading && (
                  <div className="text-center py-12 flex flex-col items-center justify-center">
                    <div className="p-4 rounded-2xl mb-4 relative">
                      <div className="animate-ping absolute inset-0 rounded-2xl bg-indigo-500/10 opacity-75" />
                      <div className="relative p-2 bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 rounded-xl">
                        <svg className="w-8 h-8 animate-spin" fill="none" viewBox="0 0 24 24">
                          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                        </svg>
                      </div>
                    </div>
                    <h4 className="text-sm font-semibold text-zinc-200 mb-1">Procesando Inferencia</h4>
                    <p className="text-xs text-zinc-500 max-w-[220px] mx-auto leading-relaxed">
                      El servidor está evaluando las variables frente al modelo RandomForest optimizado.
                    </p>
                  </div>
                )}

                {/* CASO: ERROR */}
                {error && (
                  <div className="p-4 bg-red-950/20 border border-red-900/50 text-red-400 rounded-xl">
                    <div className="flex space-x-2.5 items-start">
                      <svg className="w-5 h-5 flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                      </svg>
                      <div>
                        <h4 className="text-sm font-bold text-red-300">Fallo de Comunicación</h4>
                        <p className="text-xs text-red-400/90 leading-relaxed mt-1">{error}</p>
                      </div>
                    </div>
                  </div>
                )}

                {/* CASO: RESULTADO EXITOSO */}
                {!loading && prediction && (
                  <div className="space-y-6">
                    
                    {/* Tarjeta de Color Dinámico por Nivel de Riesgo */}
                    {prediction.prediction === 0 && (
                      <div className="bg-emerald-950/30 border border-emerald-900/50 rounded-xl p-5 text-emerald-400 text-center relative overflow-hidden">
                        <div className="absolute right-0 top-0 translate-x-4 -translate-y-4 text-emerald-500/10 scale-150">
                          <svg className="w-20 h-20" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                          </svg>
                        </div>
                        <span className="inline-flex px-3 py-1 rounded-full text-xs font-bold bg-emerald-500/10 border border-emerald-500/20 mb-3">
                          Nivel de Riesgo: Bajo (0)
                        </span>
                        <h4 className="text-2xl font-black text-white tracking-tight uppercase mb-1">Estudiante Estable</h4>
                        <p className="text-emerald-400/80 text-xs">El modelo no detecta alertas de rendimiento o inasistencias críticas.</p>
                      </div>
                    )}

                    {prediction.prediction === 1 && (
                      <div className="bg-amber-950/30 border border-amber-900/50 rounded-xl p-5 text-amber-400 text-center relative overflow-hidden">
                        <div className="absolute right-0 top-0 translate-x-4 -translate-y-4 text-amber-500/10 scale-150">
                          <svg className="w-20 h-20" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                          </svg>
                        </div>
                        <span className="inline-flex px-3 py-1 rounded-full text-xs font-bold bg-amber-500/10 border border-amber-500/20 mb-3">
                          Nivel de Riesgo: Moderado (1)
                        </span>
                        <h4 className="text-2xl font-black text-white tracking-tight uppercase mb-1">Requiere Observación</h4>
                        <p className="text-amber-400/80 text-xs">Se detectan leves patrones de ausencias o bajo tiempo de estudio. Seguimiento ordinario.</p>
                      </div>
                    )}

                    {prediction.prediction === 2 && (
                      <div className="bg-red-950/30 border border-red-900/50 rounded-xl p-5 text-red-400 text-center relative overflow-hidden animate-pulse">
                        <div className="absolute right-0 top-0 translate-x-4 -translate-y-4 text-red-500/10 scale-150">
                          <svg className="w-20 h-20" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                          </svg>
                        </div>
                        <span className="inline-flex px-3 py-1 rounded-full text-xs font-bold bg-red-500/10 border border-red-500/20 mb-3 animate-bounce">
                          ⚠️ Nivel de Riesgo: Alto (2)
                        </span>
                        <h4 className="text-2xl font-black text-white tracking-tight uppercase mb-1">Alerta Crítica</h4>
                        <p className="text-red-300 font-bold text-xs mb-2">Intervención Inmediata Requerida</p>
                        <p className="text-red-400/70 text-[11px] leading-relaxed">
                          Combinación crítica de ausencias elevadas y bajo tiempo de estudio. Se recomienda activar protocolo de tutorías.
                        </p>
                      </div>
                    )}

                    {/* Resumen de características clave evaluadas */}
                    <div className="bg-zinc-950 border border-zinc-900 rounded-xl p-4 space-y-3">
                      <h5 className="text-xs font-bold text-zinc-400 uppercase tracking-wider">Factores Clave Evaluados</h5>
                      <div className="grid grid-cols-3 gap-2 text-center">
                        <div className="p-2 bg-zinc-900/40 rounded-lg">
                          <p className="text-[10px] text-zinc-500">Ausencias</p>
                          <p className="text-md font-bold text-white">{formData.Absences}</p>
                        </div>
                        <div className="p-2 bg-zinc-900/40 rounded-lg">
                          <p className="text-[10px] text-zinc-500">Estudio h/s</p>
                          <p className="text-md font-bold text-white">{formData.StudyTimeWeekly}</p>
                        </div>
                        <div className="p-2 bg-zinc-900/40 rounded-lg">
                          <p className="text-[10px] text-zinc-500">Apoyo</p>
                          <p className="text-md font-bold text-white">
                            {["Bajo", "Bajo", "Medio", "Alto", "Muy Alto"][parseInt(formData.ParentalSupport, 10)] || "Medio"}
                          </p>
                        </div>
                      </div>
                    </div>

                  </div>
                )}
              </div>

              {/* Pie del Panel de Resultados */}
              <div className="mt-8 pt-4 border-t border-zinc-800/40 text-[11px] text-zinc-500 leading-relaxed">
                Este sistema utiliza un modelo de aprendizaje automático de producción que registra todas las solicitudes e inferencias realizadas en la base de datos PostgreSQL local para auditorías y futuro reentrenamiento automatizado del clasificador.
              </div>

            </div>
          </div>
        </div>
      </main>

      {/* FOOTER */}
      <footer className="mt-auto border-t border-zinc-900 bg-zinc-950 py-6">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-center justify-between text-xs text-zinc-500">
          <p>© 2026 Plataforma de MLOps - Riesgo Académico Estudiantil. Todos los derechos reservados.</p>
          <div className="flex space-x-4 mt-2 md:mt-0 font-mono text-[10px]">
            <span>FastAPI: v1.0</span>
            <span>Next.js: v15.0</span>
            <span>PostgreSQL: Activo</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
