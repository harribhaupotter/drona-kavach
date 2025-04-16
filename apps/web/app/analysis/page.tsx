"use client";
import {
  FaUserSecret,
  FaSearchPlus,
  FaFileAlt,
  FaShieldAlt,
  FaExclamationTriangle,
  FaChartLine,
} from "react-icons/fa";
import { useState } from "react";

export default function AnalysisPage() {
  const [selectedAnalysis, setSelectedAnalysis] = useState<string | null>(null);

  return (
    <div className="h-full">
      <div className="p-4 bg-[#0B0F17] text-white">
        <h1 className="text-2xl font-bold text-[#00E5FF] mb-2">
          Threat Analysis
        </h1>
        <p className="text-gray-400">
          Comprehensive drone threat analysis and reporting
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 p-6">
        {/* Trace Operator */}
        <div className="bg-[#1A1F2C] p-6 rounded-lg">
          <div className="flex items-center gap-3 mb-4">
            <FaUserSecret className="text-[#00E5FF] text-2xl" />
            <h3 className="text-[#00E5FF] text-xl font-semibold">
              Trace Operator
            </h3>
          </div>
          <div className="text-gray-400 mb-4">
            Track and identify drone operators in real-time using signal
            analysis
          </div>
          <button
            className={`w-full ${
              selectedAnalysis === "trace"
                ? "bg-indigo-500 text-white"
                : "bg-indigo-500/20 text-indigo-500"
            } py-2 rounded-lg hover:bg-indigo-500/30 transition-colors`}
            onClick={() =>
              setSelectedAnalysis(selectedAnalysis === "trace" ? null : "trace")
            }
          >
            {selectedAnalysis === "trace" ? "Stop Trace" : "Start Trace"}
          </button>
        </div>

        {/* Forensic Analysis */}
        <div className="bg-[#1A1F2C] p-6 rounded-lg">
          <div className="flex items-center gap-3 mb-4">
            <FaSearchPlus className="text-[#00E5FF] text-2xl" />
            <h3 className="text-[#00E5FF] text-xl font-semibold">
              Forensic Analysis
            </h3>
          </div>
          <div className="text-gray-400 mb-4">
            Detailed analysis of past incidents and pattern recognition
          </div>
          <button
            className="w-full bg-blue-500/20 text-blue-500 py-2 rounded-lg hover:bg-blue-500/30 transition-colors"
            onClick={() => alert("Opening Forensic Analysis Dashboard")}
          >
            View Analysis
          </button>
        </div>

        {/* Incident Reports */}
        <div className="bg-[#1A1F2C] p-6 rounded-lg">
          <div className="flex items-center gap-3 mb-4">
            <FaFileAlt className="text-[#00E5FF] text-2xl" />
            <h3 className="text-[#00E5FF] text-xl font-semibold">
              Incident Reports
            </h3>
          </div>
          <div className="text-gray-400 mb-4">
            Generate and view comprehensive incident documentation
          </div>
          <button
            className="w-full bg-green-500/20 text-green-500 py-2 rounded-lg hover:bg-green-500/30 transition-colors"
            onClick={() => alert("Generating New Report")}
          >
            Generate Report
          </button>
        </div>

        {/* Security Measures */}
        <div className="bg-[#1A1F2C] p-6 rounded-lg">
          <div className="flex items-center gap-3 mb-4">
            <FaShieldAlt className="text-[#00E5FF] text-2xl" />
            <h3 className="text-[#00E5FF] text-xl font-semibold">
              Security Measures
            </h3>
          </div>
          <div className="text-gray-400 mb-4">
            Review and update security protocols and response strategies
          </div>
          <button
            className="w-full bg-yellow-500/20 text-yellow-500 py-2 rounded-lg hover:bg-yellow-500/30 transition-colors"
            onClick={() => alert("Opening Security Protocols")}
          >
            Update Measures
          </button>
        </div>

        {/* Risk Assessment */}
        <div className="bg-[#1A1F2C] p-6 rounded-lg">
          <div className="flex items-center gap-3 mb-4">
            <FaExclamationTriangle className="text-[#00E5FF] text-2xl" />
            <h3 className="text-[#00E5FF] text-xl font-semibold">
              Risk Assessment
            </h3>
          </div>
          <div className="text-gray-400 mb-4">
            Real-time threat level evaluation and vulnerability analysis
          </div>
          <button
            className={`w-full ${
              selectedAnalysis === "risk"
                ? "bg-red-500 text-white"
                : "bg-red-500/20 text-red-500"
            } py-2 rounded-lg hover:bg-red-500/30 transition-colors`}
            onClick={() =>
              setSelectedAnalysis(selectedAnalysis === "risk" ? null : "risk")
            }
          >
            {selectedAnalysis === "risk" ? "Stop Assessment" : "Assess Risks"}
          </button>
        </div>

        {/* Threat Analytics */}
        <div className="bg-[#1A1F2C] p-6 rounded-lg">
          <div className="flex items-center gap-3 mb-4">
            <FaChartLine className="text-[#00E5FF] text-2xl" />
            <h3 className="text-[#00E5FF] text-xl font-semibold">
              Threat Analytics
            </h3>
          </div>
          <div className="text-gray-400 mb-4">
            Statistical analysis and predictive threat modeling
          </div>
          <button
            className="w-full bg-purple-500/20 text-purple-500 py-2 rounded-lg hover:bg-purple-500/30 transition-colors"
            onClick={() => alert("Opening Analytics Dashboard")}
          >
            View Analytics
          </button>
        </div>
      </div>
    </div>
  );
}
