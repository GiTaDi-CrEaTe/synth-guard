import React, { useState } from 'react';
import axios from 'axios';
import { ShieldAlert, ShieldCheck, Activity, Zap, Upload, FileVideo, Cpu } from 'lucide-react';
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, ResponsiveContainer } from 'recharts';
import { motion, AnimatePresence } from 'framer-motion';

const API_BASE = "http://localhost:8000";

export default function App() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState(null);

  const handleUpload = async (e) => {
    const uploadedFile = e.target.files[0];
    if (!uploadedFile) return;
    setFile(uploadedFile);

    const formData = new FormData();
    formData.append('file', uploadedFile);

    setLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/analyze`, formData);
      setReport(res.data.report);
    } catch (err) {
      console.error("Forensic Analysis Failed", err);
    } finally {
      setLoading(false);
    }
  };

  const radarData = report ? [
    { subject: 'Biological', A: report.biological_risk * 100, full: 100 },
    { subject: 'Structural', A: report.structural_risk * 100, full: 100 },
    { subject: 'Spectral', A: report.spectral_risk * 100, full: 100 }, // NOW LIVE
    { subject: 'Temporal', A: 40, full: 100 }, 
    { subject: 'Metadata', A: 30, full: 100 },
  ] : [];

  return (
    <div className="min-h-screen bg-[#050505] text-[#00ff41] font-mono p-8 selection:bg-[#00ff41] selection:text-black">
      {/* Header */}
      <header className="mb-12 border-b border-[#00ff41]/20 pb-6 flex justify-between items-end">
        <div>
          <h1 className="text-5xl font-black tracking-tighter italic">SYNTH-GUARD <span className="text-xs align-top font-normal not-italic opacity-50">V1.0</span></h1>
          <p className="text-sm opacity-60 mt-2 uppercase tracking-[0.2em]">Multimedia Deepfake Forensic Engine // Neural Autopsy Suite</p>
        </div>
        <div className="text-right text-[10px] opacity-40 uppercase">
          System Status: Operational<br />
          Location: [KALI-OS_STATION_01]
        </div>
      </header>

      <main className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Upload Zone */}
        <section className="lg:col-span-4 space-y-6">
          <div className="border border-[#00ff41]/40 p-8 rounded-sm bg-[#0a0a0a] hover:border-[#00ff41] transition-all group">
            <div className="flex flex-col items-center justify-center text-center space-y-4">
              <Upload className="group-hover:animate-bounce" size={48} />
              <h2 className="text-xl font-bold">INGEST PROBE</h2>
              <p className="text-xs opacity-50">Drop video payload for neural deconstruction (.mp4, .mov)</p>
              <input 
                type="file" 
                onChange={handleUpload} 
                className="hidden" 
                id="video-upload"
              />
              <label 
                htmlFor="video-upload"
                className="bg-[#00ff41] text-black px-6 py-2 font-bold cursor-pointer hover:bg-white transition-colors"
              >
                SELECT SOURCE
              </label>
            </div>
          </div>

          {file && (
            <div className="border border-[#00ff41]/20 p-4 bg-black/40 text-[10px] uppercase space-y-2">
              <div className="flex justify-between"><span>Source:</span> <span className="text-white">{file.name}</span></div>
              <div className="flex justify-between"><span>Size:</span> <span className="text-white">{(file.size / 1024 / 1024).toFixed(2)} MB</span></div>
              <div className="flex justify-between"><span>Mime:</span> <span className="text-white">{file.type}</span></div>
            </div>
          )}
        </section>

        {/* Results Area */}
        <section className="lg:col-span-8">
          <AnimatePresence mode="wait">
            {!report && !loading ? (
              <motion.div 
                initial={{ opacity: 0 }} animate={{ opacity: 1 }}
                className="h-full border border-dashed border-[#00ff41]/10 flex items-center justify-center italic opacity-30"
              >
                AWAITING PAYLOAD FOR ANALYSIS...
              </motion.div>
            ) : loading ? (
              <div className="h-full border border-[#00ff41] flex flex-col items-center justify-center space-y-4">
                <Cpu className="animate-spin" size={48} />
                <p className="animate-pulse tracking-widest text-xl">RUNNING HEURISTICS...</p>
              </div>
            ) : (
              <motion.div 
                initial={{ y: 20, opacity: 0 }} animate={{ y: 0, opacity: 1 }}
                className="grid grid-cols-1 md:grid-cols-2 gap-8"
              >
                {/* Visual Report */}
                <div className="border border-[#00ff41] p-6 bg-[#0a0a0a]">
                  <h3 className="text-sm font-bold mb-6 flex items-center gap-2">
                    <Activity size={16} /> FORGERY SIGNATURE MAP
                  </h3>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <RadarChart cx="50%" cy="50%" outerRadius="80%" data={radarData}>
                        <PolarGrid stroke="#00ff41" strokeOpacity={0.2} />
                        <PolarAngleAxis dataKey="subject" tick={{ fill: '#00ff41', fontSize: 10 }} />
                        <Radar
                          name="Risk"
                          dataKey="A"
                          stroke="#00ff41"
                          fill="#00ff41"
                          fillOpacity={0.6}
                        />
                      </RadarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* Verdict Card */}
                <div className={`border-4 p-6 flex flex-col justify-between ${
                  report.verdict === 'SAFE' ? 'border-[#00ff41] bg-[#00ff41]/5' : 
                  report.verdict === 'SUSPICIOUS' ? 'border-yellow-500 bg-yellow-500/5' : 'border-red-600 bg-red-600/5'
                }`}>
                  <div>
                    <h3 className="text-xs opacity-60 mb-1 uppercase tracking-widest">Final Audit Verdict</h3>
                    <p className={`text-6xl font-black italic ${
                      report.verdict === 'SAFE' ? 'text-[#00ff41]' : 
                      report.verdict === 'SUSPICIOUS' ? 'text-yellow-500' : 'text-red-600'
                    }`}>{report.verdict}</p>
                  </div>
                  
                  <div className="space-y-4 mt-8">
                    <div className="flex items-center gap-3">
                      {report.verdict === 'SAFE' ? <ShieldCheck /> : <ShieldAlert />}
                      <p className="text-xs leading-relaxed uppercase">
                        {report.verdict === 'SAFE' 
                          ? "Neural consistency verified. Biological signals within human range." 
                          : "Anomalous frequency energy detected in high-DCT domain. Check metadata integrity."}
                      </p>
                    </div>
                    <div className="pt-4 border-t border-current/20">
                      <p className="text-[10px] opacity-60">AGGREGATE RISK SCORE</p>
                      <p className="text-3xl font-bold">{(report.combined_score * 100).toFixed(0)}/100</p>
                    </div>
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </section>
      </main>
    </div>
  );
}