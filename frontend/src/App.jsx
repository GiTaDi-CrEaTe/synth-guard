import { useState, useRef, useEffect, useCallback } from 'react';
import axios from 'axios';
import { 
  ShieldCheck, 
  ShieldAlert, 
  AlertTriangle, 
  Upload, 
  FileVideo, 
  Activity, 
  Layers, 
  Volume2, 
  VolumeX, 
  Clock, 
  FileText, 
  CheckCircle2, 
  Download, 
  RefreshCw, 
  Fingerprint, 
  Info,
  Server,
  AlertCircle,
  HelpCircle
} from 'lucide-react';
import { 
  Radar, 
  RadarChart, 
  PolarGrid, 
  PolarAngleAxis, 
  ResponsiveContainer, 
  PolarRadiusAxis 
} from 'recharts';
import { motion, AnimatePresence } from 'framer-motion';

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";
const MAX_FILE_SIZE_MB = 100;
const ALLOWED_EXTENSIONS = ['.mp4', '.mov', '.avi', '.mkv', '.webm', '.m4v', '.flv', '.ts'];

export default function App() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState(null);
  const [error, setError] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef(null);

  const validateFile = (selectedFile) => {
    if (!selectedFile) return "No file selected.";
    const name = selectedFile.name.toLowerCase();
    const extMatch = ALLOWED_EXTENSIONS.some(ext => name.endsWith(ext));
    if (!extMatch) {
      return `Unsupported format. Accepted video formats: ${ALLOWED_EXTENSIONS.join(', ')}`;
    }
    if (selectedFile.size === 0) {
      return "Selected file is 0 bytes (empty).";
    }
    if (selectedFile.size > MAX_FILE_SIZE_MB * 1024 * 1024) {
      return `File size (${(selectedFile.size / (1024 * 1024)).toFixed(1)} MB) exceeds maximum limit of ${MAX_FILE_SIZE_MB} MB.`;
    }
    return null;
  };

  const processFile = useCallback(async (uploadedFile) => {
    if (!uploadedFile) return;
    
    const validationError = validateFile(uploadedFile);
    if (validationError) {
      setFile(uploadedFile);
      setError(validationError);
      setReport(null);
      return;
    }

    setFile(uploadedFile);
    setError(null);
    setReport(null);

    const formData = new FormData();
    formData.append('file', uploadedFile);

    setLoading(true);
    try {
      const endpoint = API_BASE ? `${API_BASE}/analyze` : `/analyze`;
      const res = await axios.post(endpoint, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      if (res.data && res.data.report) {
        setReport(res.data.report);
      } else {
        throw new Error("Invalid response format from forensic analysis engine.");
      }
    } catch (err) {
      console.error("Forensic Analysis Error:", err);
      let message = "Forensic analysis could not be completed.";
      if (err.response) {
        message = err.response.data?.detail || `HTTP Error ${err.response.status}: ${err.response.statusText}`;
      } else if (err.request) {
        message = `Unable to connect to analysis backend at ${API_BASE || window.location.origin}. Verify server is running on port 8000.`;
      } else if (err.message) {
        message = err.message;
      }
      setError(message);
    } finally {
      setLoading(false);
    }
  }, []);

  // Global window drag and drop prevention & capture
  useEffect(() => {
    const handleWindowDragOver = (e) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragging(true);
    };

    const handleWindowDragLeave = (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (e.clientX <= 0 || e.clientY <= 0 || e.clientX >= window.innerWidth || e.clientY >= window.innerHeight) {
        setIsDragging(false);
      }
    };

    const handleWindowDrop = (e) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragging(false);
      const droppedFile = e.dataTransfer.files?.[0];
      if (droppedFile) {
        processFile(droppedFile);
      }
    };

    window.addEventListener('dragover', handleWindowDragOver);
    window.addEventListener('dragleave', handleWindowDragLeave);
    window.addEventListener('drop', handleWindowDrop);

    return () => {
      window.removeEventListener('dragover', handleWindowDragOver);
      window.removeEventListener('dragleave', handleWindowDragLeave);
      window.removeEventListener('drop', handleWindowDrop);
    };
  }, [processFile]);

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0];
    if (selected) processFile(selected);
  };

  const resetAnalysis = () => {
    setFile(null);
    setReport(null);
    setError(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const downloadReportJson = () => {
    if (!report || !file) return;
    const exportData = {
      media_provenance: {
        filename: file.name,
        size_bytes: file.size,
        mime_type: file.type || "video/mp4",
        sha256_digest: report.media_properties?.sha256 || "unknown"
      },
      audit_metadata: {
        timestamp_utc: new Date().toISOString(),
        engine_specification: "SYNTH-GUARD Forensic Signal Suite v1.0",
        standard_reference: "ISO/IEC 27037 Digital Evidence Analysis Guidelines"
      },
      forensic_metrics: {
        biological_rppg_risk: report.biological_risk,
        structural_dct_risk: report.structural_risk,
        acoustic_spectral_risk: report.spectral_risk,
        temporal_coherence_risk: report.temporal_risk,
        metadata_provenance_risk: report.metadata_risk,
        composite_anomaly_score: report.combined_score,
        classification_verdict: report.verdict,
        confidence_metric_percent: report.confidence_percentage
      },
      detailed_findings: report.findings || [],
      execution_telemetry: {
        frames_evaluated: report.frames_analyzed,
        audio_stream_present: report.has_audio,
        processing_latency_ms: report.execution_latency_ms
      }
    };
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `forensic_audit_${file.name.replace(/\.[^/.]+$/, "")}_${Date.now()}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const radarData = report ? [
    { subject: 'Biological (rPPG)', score: Math.round(report.biological_risk * 100), full: 100 },
    { subject: 'Structural (2D-DCT)', score: Math.round(report.structural_risk * 100), full: 100 },
    { subject: 'Acoustic Spectrum', score: Math.round(report.spectral_risk * 100), full: 100 },
    { subject: 'Temporal Coherence', score: Math.round(report.temporal_risk * 100), full: 100 },
    { subject: 'Container Metadata', score: Math.round(report.metadata_risk * 100), full: 100 },
  ] : [];

  const getVerdictDetails = (verdict) => {
    switch (verdict) {
      case 'SAFE':
        return {
          title: 'Consistent with Authentic Camera Capture',
          badgeText: 'Low Anomaly Probability',
          badgeColor: 'bg-emerald-950/60 text-emerald-300 border-emerald-800/60',
          borderColor: 'border-emerald-700/40',
          bgGlow: 'bg-emerald-950/20',
          textColor: 'text-emerald-400',
          icon: ShieldCheck,
          summary: 'Extracted cardiovascular pulse rhythms and 2D-DCT frequency distributions conform to standard optical camera sensors without synthesis artifacts.'
        };
      case 'SUSPICIOUS':
        return {
          title: 'Inconclusive / Potential Signal Anomalies',
          badgeText: 'Moderate Anomaly Probability',
          badgeColor: 'bg-amber-950/60 text-amber-300 border-amber-800/60',
          borderColor: 'border-amber-700/40',
          bgGlow: 'bg-amber-950/20',
          textColor: 'text-amber-400',
          icon: AlertTriangle,
          summary: 'Observed elevated variance in high-frequency spectral residuals or disrupted inter-frame temporal continuity. Secondary verification advised.'
        };
      case 'CRITICAL':
      default:
        return {
          title: 'Synthetic / Manipulation Signatures Detected',
          badgeText: 'High Anomaly Probability',
          badgeColor: 'bg-rose-950/60 text-rose-300 border-rose-800/60',
          borderColor: 'border-rose-700/40',
          bgGlow: 'bg-rose-950/20',
          textColor: 'text-rose-400',
          icon: ShieldAlert,
          summary: 'Multiple forensic modalities exhibit statistical signatures of generative synthesis, such as lack of cardiac pulse modulation, transposed-convolution grid artifacts, or vocoder flatness.'
        };
    }
  };

  const getRiskStatus = (score) => {
    if (score >= 0.65) return { label: 'Anomalous', color: 'text-rose-400 bg-rose-950/50 border-rose-800/50' };
    if (score >= 0.38) return { label: 'Flagged', color: 'text-amber-400 bg-amber-950/50 border-amber-800/50' };
    return { label: 'Normal', color: 'text-emerald-400 bg-emerald-950/50 border-emerald-800/50' };
  };

  const getProgressColor = (score) => {
    if (score >= 0.65) return 'bg-rose-500';
    if (score >= 0.38) return 'bg-amber-500';
    return 'bg-emerald-500';
  };

  return (
    <div className="min-h-screen bg-[#0b0f17] text-slate-100 flex flex-col font-sans selection:bg-slate-700 selection:text-white">
      {/* Drag Overlay when dragging files anywhere over window */}
      <AnimatePresence>
        {isDragging && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm border-4 border-dashed border-slate-500 flex flex-col items-center justify-center pointer-events-none p-6 text-center"
          >
            <div className="w-20 h-20 rounded-2xl bg-slate-800 border border-slate-600 flex items-center justify-center text-slate-200 mb-4 shadow-2xl">
              <Upload size={36} />
            </div>
            <h2 className="text-xl font-bold text-white tracking-tight">Drop media anywhere to analyze</h2>
            <p className="text-sm text-slate-400 mt-2">Release to begin multi-modal forensic inspection</p>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Top Application Bar */}
      <header className="border-b border-slate-800/80 bg-[#0f1420]/95 backdrop-blur-sm sticky top-0 z-30 px-6 py-3.5">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row justify-between items-center gap-3">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-md bg-slate-800 border border-slate-700 flex items-center justify-center text-slate-200 shadow-sm">
              <Fingerprint size={20} className="text-slate-300" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-semibold text-base tracking-tight text-slate-100">SYNTH-GUARD</span>
                <span className="text-[11px] font-mono font-medium px-2 py-0.5 rounded bg-slate-800/90 text-slate-300 border border-slate-700/80">
                  Digital Forensics Engine v1.0
                </span>
              </div>
              <p className="text-[11px] text-slate-400">Multi-Modal Signal & Biological Periodicity Verification</p>
            </div>
          </div>

          <div className="flex items-center gap-4 text-xs text-slate-400">
            <div className="flex items-center gap-2 px-3 py-1 rounded bg-slate-900/90 border border-slate-800">
              <span className="w-2 h-2 rounded-full bg-emerald-400" />
              <span className="text-slate-300 font-medium text-[11px]">Analysis Core Active</span>
            </div>
            <div className="hidden md:flex items-center gap-1.5 text-slate-400 text-[11px]">
              <Server size={13} className="text-slate-400" />
              <span>ISO/IEC 27037 Methodology</span>
            </div>
          </div>
        </div>
      </header>

      {/* Main Forensic Dashboard */}
      <main className="max-w-7xl mx-auto w-full p-6 md:p-8 flex-1 space-y-6">
        {/* Subheader / Action Bar */}
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-slate-800/80 pb-5">
          <div>
            <h1 className="text-xl font-semibold text-slate-100 tracking-tight">Multimedia Evidence Analysis</h1>
            <p className="text-xs text-slate-400 mt-0.5 max-w-2xl leading-relaxed">
              Automated signal examination evaluating remote photoplethysmography (rPPG), spatial frequency transforms (2D-DCT), vocoder acoustics, and frame continuity.
            </p>
          </div>
          {report && (
            <div className="flex items-center gap-2.5">
              <button
                onClick={downloadReportJson}
                className="flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-medium rounded-md bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition cursor-pointer"
                title="Export structured forensic report in JSON format"
              >
                <Download size={13} /> Export JSON
              </button>
              <button
                onClick={resetAnalysis}
                className="flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-medium rounded-md bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition cursor-pointer"
                title="Clear current analysis and upload new file"
              >
                <RefreshCw size={13} /> New Examination
              </button>
            </div>
          )}
        </div>

        {/* Workspace Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left Column: Input Media & File Specifications */}
          <div className="lg:col-span-4 space-y-5">
            {/* File Ingestion Dropzone */}
            <div
              className="border border-dashed rounded-lg p-6 text-center transition-colors flex flex-col items-center justify-center bg-[#0f1420]/80 border-slate-700/80 hover:border-slate-500 hover:bg-[#0f1420]"
            >
              <div className="w-12 h-12 rounded-lg bg-slate-800 border border-slate-700/80 flex items-center justify-center text-slate-300 mb-3">
                <Upload size={20} />
              </div>
              <h2 className="text-sm font-medium text-slate-200">Select or Drag Media Here</h2>
              <p className="text-[11px] text-slate-400 mt-1 mb-4 max-w-xs">
                Upload video or multimedia records (maximum {MAX_FILE_SIZE_MB} MB).
              </p>

              <div className="flex flex-wrap justify-center gap-1 mb-5 text-[10px] text-slate-400 font-mono">
                <span className="px-1.5 py-0.5 rounded bg-slate-800/90 border border-slate-700/70">MP4</span>
                <span className="px-1.5 py-0.5 rounded bg-slate-800/90 border border-slate-700/70">MOV</span>
                <span className="px-1.5 py-0.5 rounded bg-slate-800/90 border border-slate-700/70">AVI</span>
                <span className="px-1.5 py-0.5 rounded bg-slate-800/90 border border-slate-700/70">MKV</span>
                <span className="px-1.5 py-0.5 rounded bg-slate-800/90 border border-slate-700/70">WebM</span>
                <span className="px-1.5 py-0.5 rounded bg-slate-800/90 border border-slate-700/70">M4V</span>
              </div>

              <input
                ref={fileInputRef}
                type="file"
                accept=".mp4,.mov,.avi,.mkv,.webm,.m4v,.flv,.ts"
                onChange={handleFileChange}
                className="hidden"
                id="file-upload"
              />
              <label
                htmlFor="file-upload"
                className="px-4 py-2 rounded-md bg-slate-700 hover:bg-slate-600 text-slate-100 text-xs font-medium tracking-wide transition cursor-pointer border border-slate-600 shadow-sm"
              >
                Browse Files
              </label>
            </div>

            {/* Media Specifications Card */}
            {file && (
              <motion.div
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                className="border border-slate-800 rounded-lg p-4 bg-[#0f1420] space-y-3"
              >
                <div className="flex justify-between items-center border-b border-slate-800/80 pb-2.5">
                  <span className="text-[11px] font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-1.5">
                    <FileVideo size={14} className="text-slate-400" /> Container Properties
                  </span>
                  <button
                    onClick={resetAnalysis}
                    className="text-[11px] text-slate-400 hover:text-slate-200 transition"
                  >
                    Clear
                  </button>
                </div>

                <div className="space-y-2 text-xs">
                  <div className="flex justify-between">
                    <span className="text-slate-400">File Name:</span>
                    <span className="text-slate-200 font-medium truncate max-w-[190px]" title={file.name}>{file.name}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">File Size:</span>
                    <span className="text-slate-200 font-medium font-mono">{(file.size / (1024 * 1024)).toFixed(2)} MB</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Container Format:</span>
                    <span className="text-slate-200 font-medium">{file.type || 'video/mp4'}</span>
                  </div>

                  {report?.media_properties && (
                    <>
                      <div className="flex justify-between">
                        <span className="text-slate-400">Frame Resolution:</span>
                        <span className="text-slate-200 font-medium font-mono">{report.media_properties.resolution}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-400">Frame Rate:</span>
                        <span className="text-slate-200 font-medium font-mono">{report.media_properties.fps} FPS</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-400">Duration:</span>
                        <span className="text-slate-200 font-medium font-mono">{report.media_properties.duration_seconds}s</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-400">SHA-256 Digest:</span>
                        <span className="text-slate-300 font-mono text-[10px]">{report.media_properties.sha256}</span>
                      </div>
                    </>
                  )}

                  {report && (
                    <div className="pt-2 border-t border-slate-800/80 flex justify-between items-center">
                      <span className="text-slate-400">Audio Track:</span>
                      <span className={`flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-medium ${
                        report.has_audio ? 'bg-emerald-950/60 text-emerald-400 border border-emerald-800/60' : 'bg-slate-800/80 text-slate-400 border border-slate-700/60'
                      }`}>
                        {report.has_audio ? <Volume2 size={11} /> : <VolumeX size={11} />}
                        {report.has_audio ? 'Audio Channel Present' : 'No Audio Stream'}
                      </span>
                    </div>
                  )}
                </div>
              </motion.div>
            )}

            {/* Methodology Documentation Card */}
            <div className="border border-slate-800 rounded-lg p-4 bg-[#0f1420]/70 space-y-2.5 text-xs text-slate-400">
              <div className="flex items-center gap-1.5 font-medium text-slate-300 text-xs">
                <Info size={14} className="text-slate-400" /> Multi-Modal Signal Weights
              </div>
              <p className="text-[11px] leading-relaxed text-slate-400">
                Composite anomaly probability is derived via deterministic signal heuristics:
              </p>
              <div className="grid grid-cols-2 gap-1.5 text-[10px] pt-1">
                <div className="p-2 rounded bg-slate-900/80 border border-slate-800">
                  <span className="text-slate-300 font-medium">Biological (rPPG)</span>: 25%
                </div>
                <div className="p-2 rounded bg-slate-900/80 border border-slate-800">
                  <span className="text-slate-300 font-medium">Structural (2D-DCT)</span>: 25%
                </div>
                <div className="p-2 rounded bg-slate-900/80 border border-slate-800">
                  <span className="text-slate-300 font-medium">Acoustic Spectrum</span>: 20%
                </div>
                <div className="p-2 rounded bg-slate-900/80 border border-slate-800">
                  <span className="text-slate-300 font-medium">Temporal Coherence</span>: 15%
                </div>
              </div>
            </div>
          </div>

          {/* Right Column: Forensic Results & Findings */}
          <div className="lg:col-span-8">
            <AnimatePresence mode="wait">
              {error ? (
                <motion.div
                  key="error"
                  initial={{ opacity: 0, scale: 0.99 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0 }}
                  className="border border-rose-800/60 rounded-lg p-6 bg-rose-950/20 space-y-4"
                >
                  <div className="flex items-start gap-3.5">
                    <div className="p-2 rounded-md bg-rose-900/40 text-rose-300 border border-rose-800/40">
                      <AlertCircle size={20} />
                    </div>
                    <div>
                      <h3 className="text-sm font-semibold text-rose-200">Analysis Error</h3>
                      <p className="text-xs text-rose-300 mt-1 leading-relaxed">{error}</p>
                    </div>
                  </div>
                  <button
                    onClick={() => file && processFile(file)}
                    className="px-3.5 py-1.5 rounded-md bg-rose-800 hover:bg-rose-700 text-white text-xs font-medium transition cursor-pointer"
                  >
                    Retry Examination
                  </button>
                </motion.div>
              ) : !report && !loading ? (
                <motion.div
                  key="idle"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="h-full min-h-[420px] border border-slate-800 rounded-lg flex flex-col items-center justify-center p-8 text-center bg-[#0f1420]/40 space-y-3"
                >
                  <div className="w-14 h-14 rounded-lg bg-slate-800/70 border border-slate-700/70 flex items-center justify-center text-slate-400">
                    <Activity size={24} />
                  </div>
                  <h3 className="text-sm font-medium text-slate-200">Awaiting Media Input</h3>
                  <p className="text-xs text-slate-400 max-w-md leading-relaxed">
                    Select or drop any video file to begin signal extraction. The engine will sample sequential frames, filter cardiac frequency bands, perform 2D-DCT analysis, and evaluate acoustic flatness.
                  </p>
                </motion.div>
              ) : loading ? (
                <motion.div
                  key="loading"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="h-full min-h-[420px] border border-slate-800 rounded-lg flex flex-col items-center justify-center p-8 text-center bg-[#0f1420]/80 space-y-4"
                >
                  <div className="relative">
                    <div className="w-12 h-12 rounded-full border-2 border-slate-700 border-t-slate-300 animate-spin" />
                  </div>
                  <div className="space-y-1">
                    <h3 className="text-sm font-medium text-slate-200">Processing Media Tracks</h3>
                    <p className="text-xs text-slate-400 max-w-sm">
                      Deconstructing frame sequences, isolating facial micro-perfusion signals, evaluating 2D-DCT residuals, and checking container provenance...
                    </p>
                  </div>
                </motion.div>
              ) : (
                <motion.div
                  key="results"
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="space-y-5"
                >
                  {/* Primary Verdict Banner */}
                  {(() => {
                    const v = getVerdictDetails(report.verdict);
                    const Icon = v.icon;
                    return (
                      <div className={`border rounded-lg p-5 ${v.borderColor} ${v.bgGlow} space-y-3`}>
                        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                          <div className="flex items-start sm:items-center gap-3">
                            <div className={`p-2 rounded-md border ${v.badgeColor}`}>
                              <Icon size={24} />
                            </div>
                            <div>
                              <div className="flex items-center gap-2">
                                <h3 className="text-base font-semibold text-slate-100">{v.title}</h3>
                                <span className={`text-[10px] font-medium px-2 py-0.5 rounded border ${v.badgeColor}`}>
                                  {v.badgeText}
                                </span>
                              </div>
                              <p className="text-xs text-slate-400 mt-1 leading-relaxed max-w-xl">
                                {v.summary}
                              </p>
                            </div>
                          </div>

                          <div className="text-left sm:text-right border-t sm:border-t-0 sm:border-l border-slate-800/80 pt-3 sm:pt-0 sm:pl-5">
                            <span className="text-[10px] text-slate-400 uppercase font-mono tracking-wider">
                              Composite Score
                            </span>
                            <div className="flex items-baseline sm:justify-end gap-1 mt-0.5">
                              <span className={`text-2xl font-bold font-mono tracking-tight ${v.textColor}`}>
                                {Math.round(report.combined_score * 100)}
                              </span>
                              <span className="text-xs text-slate-500 font-mono">/100</span>
                            </div>
                            <span className="text-[10px] text-slate-400 mt-0.5 block">
                              Confidence: <strong className="text-slate-200 font-mono">{report.confidence_percentage}%</strong>
                            </span>
                          </div>
                        </div>
                      </div>
                    );
                  })()}

                  {/* Multi-Dimensional Signature Map & Inspection Summary */}
                  <div className="grid grid-cols-1 md:grid-cols-12 gap-5">
                    {/* Radar Chart Panel */}
                    <div className="md:col-span-7 border border-slate-800 rounded-lg p-4 bg-[#0f1420] space-y-2">
                      <div className="flex justify-between items-center border-b border-slate-800/80 pb-2">
                        <span className="text-[11px] font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-1.5">
                          <Activity size={13} className="text-slate-400" /> Multi-Spectral Assessment Profile
                        </span>
                        <span className="text-[10px] text-slate-500 font-mono">5 Domains</span>
                      </div>
                      <div className="h-60 w-full min-h-[240px]">
                        <ResponsiveContainer width="100%" height="100%">
                          <RadarChart cx="50%" cy="50%" outerRadius="72%" data={radarData}>
                            <PolarGrid stroke="#334155" strokeOpacity={0.5} />
                            <PolarAngleAxis 
                              dataKey="subject" 
                              tick={{ fill: '#94a3b8', fontSize: 10, fontWeight: 500 }} 
                            />
                            <PolarRadiusAxis 
                              angle={30} 
                              domain={[0, 100]} 
                              stroke="#334155" 
                              tick={false} 
                            />
                            <Radar
                              name="Anomaly Metric"
                              dataKey="score"
                              stroke="#64748b"
                              fill="#475569"
                              fillOpacity={0.35}
                            />
                          </RadarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>

                    {/* Operational Telemetry Panel */}
                    <div className="md:col-span-5 border border-slate-800 rounded-lg p-4 bg-[#0f1420] flex flex-col justify-between space-y-3">
                      <div>
                        <span className="text-[11px] font-semibold text-slate-300 uppercase tracking-wider block border-b border-slate-800/80 pb-2">
                          Evaluation Telemetry
                        </span>
                        <p className="text-[11px] text-slate-400 mt-2">
                          Evaluated against deterministic physical signal thresholds.
                        </p>
                      </div>

                      <div className="space-y-2 text-xs">
                        <div className="p-2.5 rounded bg-slate-900/80 border border-slate-800 flex justify-between items-center">
                          <span className="text-slate-400">Sampled Frames:</span>
                          <span className="text-slate-200 font-medium font-mono">{report.frames_analyzed} frames</span>
                        </div>
                        <div className="p-2.5 rounded bg-slate-900/80 border border-slate-800 flex justify-between items-center">
                          <span className="text-slate-400">Inference Latency:</span>
                          <span className="text-slate-200 font-medium font-mono">{report.execution_latency_ms} ms</span>
                        </div>
                        <div className="p-2.5 rounded bg-slate-900/80 border border-slate-800 flex justify-between items-center">
                          <span className="text-slate-400">Integrity Protocol:</span>
                          <span className="text-emerald-400 font-medium flex items-center gap-1 text-[11px]">
                            <CheckCircle2 size={12} /> ISO/IEC 27037
                          </span>
                        </div>
                      </div>

                      <div className="text-[10px] text-slate-500 leading-tight">
                        Note: Extreme compression, low frame rate, or poor lighting can introduce signal noise.
                      </div>
                    </div>
                  </div>

                  {/* 5 Granular Pillar Breakdown Cards */}
                  <div className="space-y-2.5">
                    <span className="text-[11px] font-semibold text-slate-300 uppercase tracking-wider block">
                      Forensic Modality Breakdown
                    </span>
                    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-2.5">
                      {[
                        { label: 'Biological', val: report.biological_risk, icon: Activity, title: 'rPPG Heart Pulse', desc: 'Blood volume rhythmicity' },
                        { label: 'Structural', val: report.structural_risk, icon: Layers, title: '2D-DCT Spatial', desc: 'Upsampling checkerboard' },
                        { label: 'Acoustic', val: report.spectral_risk, icon: Volume2, title: 'Acoustic Flatness', desc: 'Vocoder phase dynamics' },
                        { label: 'Temporal', val: report.temporal_risk, icon: Clock, title: 'Frame Continuity', desc: 'Inter-frame edge jitter' },
                        { label: 'Metadata', val: report.metadata_risk, icon: FileText, title: 'Container Tags', desc: 'Software signatures' },
                      ].map((item) => {
                        const status = getRiskStatus(item.val);
                        const Icon = item.icon;
                        return (
                          <div key={item.label} className="border border-slate-800 rounded-lg p-3 bg-[#0f1420] space-y-2">
                            <div className="flex justify-between items-start">
                              <div className="p-1 rounded bg-slate-800 text-slate-300">
                                <Icon size={13} />
                              </div>
                              <span className={`text-[9px] font-medium px-1.5 py-0.5 rounded border ${status.color}`}>
                                {status.label}
                              </span>
                            </div>
                            <div>
                              <div className="text-xs font-medium text-slate-200">{item.title}</div>
                              <p className="text-[10px] text-slate-400 truncate">{item.desc}</p>
                            </div>
                            <div className="space-y-1 pt-0.5">
                              <div className="flex justify-between text-[10px]">
                                <span className="text-slate-400">Score:</span>
                                <span className="font-mono font-medium text-slate-200">{Math.round(item.val * 100)}%</span>
                              </div>
                              <div className="w-full bg-slate-800 h-1 rounded-full overflow-hidden">
                                <div
                                  className={`h-full ${getProgressColor(item.val)} transition-all duration-300`}
                                  style={{ width: `${Math.round(item.val * 100)}%` }}
                                />
                              </div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* Forensic Observations & Evidentiary Findings */}
                  <div className="border border-slate-800 rounded-lg p-5 bg-[#0f1420] space-y-3">
                    <span className="text-[11px] font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-1.5 border-b border-slate-800/80 pb-2">
                      <CheckCircle2 size={13} className="text-slate-400" /> Evidentiary Observations & Detailed Findings
                    </span>

                    <div className="space-y-2">
                      {report.findings && report.findings.length > 0 ? (
                        report.findings.map((f, idx) => (
                          <div
                            key={idx}
                            className="p-3 rounded-md bg-slate-900/70 border border-slate-800 flex items-start gap-2.5 text-xs"
                          >
                            <span className={`text-[9px] font-semibold font-mono px-1.5 py-0.5 rounded uppercase ${
                              f.severity === 'HIGH' ? 'bg-rose-950/80 text-rose-300 border border-rose-800/60' :
                              f.severity === 'MEDIUM' ? 'bg-amber-950/80 text-amber-300 border border-amber-800/60' :
                              'bg-slate-800 text-slate-300 border border-slate-700'
                            }`}>
                              {f.severity}
                            </span>
                            <div className="space-y-0.5">
                              <span className="font-medium text-slate-200">{f.category}:</span>
                              <p className="text-slate-400 leading-relaxed text-[11px]">{f.message}</p>
                            </div>
                          </div>
                        ))
                      ) : (
                        <div className="p-3 rounded bg-slate-900 border border-slate-800 text-xs text-slate-400">
                          All evaluated physical and mathematical signal indicators are consistent with authentic camera sensor capture.
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Scientific Interpretation Guidance */}
                  <div className="border border-slate-800/60 rounded-lg p-4 bg-slate-900/40 text-[11px] text-slate-400 space-y-1.5">
                    <div className="flex items-center gap-1.5 font-medium text-slate-300">
                      <HelpCircle size={13} className="text-slate-400" /> Interpretation Guidance
                    </div>
                    <p className="leading-relaxed">
                      Forensic scores reflect physiological and signal anomalies rather than absolute certainty. High biological risk indicates absent or noisy optical green-channel pulsatility; high structural risk indicates non-decaying high-frequency spectral components typical of neural upsampling layers. Corroborate with container hashes and secondary evidence.
                    </p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 bg-[#0f1420]/80 px-6 py-3 mt-auto text-[11px] text-slate-500">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row justify-between items-center gap-2">
          <span>SYNTH-GUARD Forensic Platform • Digital Media Authenticity Assessment</span>
          <span>ISO/IEC 27037 Guidelines • Deterministic Physical Heuristics</span>
        </div>
      </footer>
    </div>
  );
}