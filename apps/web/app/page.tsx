"use client";
import Navbar from "@/components/ui/customComponents/Navbar";
import Image from "next/image";
import { useState } from "react";
import MapPage from "./map/page";
import NetworkPage from "./network/page";
import AlertPage from "./alert/page";
import Timeline from "@/components/ui/customComponents/Timeline";
import LiveCamPage from "./live-cam/page";
import {
  FaSignal,
  FaGlobeAmericas,
  FaBan,
  FaBolt,
  FaSmog,
  FaNetworkWired,
  FaEye,
  FaUserSecret,
  FaSearchPlus,
  FaFileAlt,
  FaShieldAlt,
  FaChartLine,
  FaDatabase,
  FaUserShield,
  FaExclamationTriangle,
} from "react-icons/fa";
import { GiDeliveryDrone } from "react-icons/gi";
const ActionsComponent = () => {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 p-6">
      <div className="bg-[#1A1F2C] p-6 rounded-lg">
        <div className="flex items-center gap-3 mb-4">
          <FaSignal className="text-[#00E5FF] text-2xl" />
          <h3 className="text-[#00E5FF] text-xl font-semibold">RF Jamming</h3>
        </div>
        <button className="w-full bg-red-500/20 text-red-500 py-2 rounded-lg hover:bg-red-500/30 transition-colors">
          Activate Jamming
        </button>
      </div>

      {/* GPS Spoofing */}
      <div className="bg-[#1A1F2C] p-6 rounded-lg">
        <div className="flex items-center gap-3 mb-4">
          <FaGlobeAmericas className="text-[#00E5FF] text-2xl" />
          <h3 className="text-[#00E5FF] text-xl font-semibold">GPS Spoofing</h3>
        </div>
        <button className="w-full bg-yellow-500/20 text-yellow-500 py-2 rounded-lg hover:bg-yellow-500/30 transition-colors">
          Initialize Spoofing
        </button>
      </div>

      {/* MAC Blacklist */}
      <div className="bg-[#1A1F2C] p-6 rounded-lg">
        <div className="flex items-center gap-3 mb-4">
          <FaBan className="text-[#00E5FF] text-2xl" />
          <h3 className="text-[#00E5FF] text-xl font-semibold">
            MAC Blacklist
          </h3>
        </div>
        <button className="w-full bg-purple-500/20 text-purple-500 py-2 rounded-lg hover:bg-purple-500/30 transition-colors">
          Update Blacklist
        </button>
      </div>

      {/* Direct Energy Weapon */}
      <div className="bg-[#1A1F2C] p-6 rounded-lg">
        <div className="flex items-center gap-3 mb-4">
          <FaBolt className="text-[#00E5FF] text-2xl" />
          <h3 className="text-[#00E5FF] text-xl font-semibold">
            Direct Energy Weapon
          </h3>
        </div>
        <button className="w-full bg-orange-500/20 text-orange-500 py-2 rounded-lg hover:bg-orange-500/30 transition-colors">
          Arm System
        </button>
      </div>

      {/* Smoke Screen */}
      <div className="bg-[#1A1F2C] p-6 rounded-lg">
        <div className="flex items-center gap-3 mb-4">
          <FaSmog className="text-[#00E5FF] text-2xl" />
          <h3 className="text-[#00E5FF] text-xl font-semibold">Smoke Screen</h3>
        </div>
        <button className="w-full bg-blue-500/20 text-blue-500 py-2 rounded-lg hover:bg-blue-500/30 transition-colors">
          Deploy Screen
        </button>
      </div>

      {/* Security Drone */}
      <div className="bg-[#1A1F2C] p-6 rounded-lg">
        <div className="flex items-center gap-3 mb-4">
          <GiDeliveryDrone className="text-[#00E5FF] text-2xl" />
          <h3 className="text-[#00E5FF] text-xl font-semibold">
            Security Drone
          </h3>
        </div>
        <div className="space-y-2">
          <button className="w-full bg-green-500/20 text-green-500 py-2 rounded-lg hover:bg-green-500/30 transition-colors">
            Deploy Net
          </button>
          <button className="w-full bg-cyan-500/20 text-cyan-500 py-2 rounded-lg hover:bg-cyan-500/30 transition-colors">
            Activate Spy Mode
          </button>
        </div>
      </div>
    </div>
  );
};

const AnalysisComponent = () => {
  return (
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
          Track and identify drone operators in real-time
        </div>
        <button className="w-full bg-indigo-500/20 text-indigo-500 py-2 rounded-lg hover:bg-indigo-500/30 transition-colors">
          Start Trace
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
          Detailed analysis of drone incidents and patterns
        </div>
        <button className="w-full bg-blue-500/20 text-blue-500 py-2 rounded-lg hover:bg-blue-500/30 transition-colors">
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
          Comprehensive reports of all drone-related incidents
        </div>
        <button className="w-full bg-green-500/20 text-green-500 py-2 rounded-lg hover:bg-green-500/30 transition-colors">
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
          Review and update security protocols
        </div>
        <button className="w-full bg-yellow-500/20 text-yellow-500 py-2 rounded-lg hover:bg-yellow-500/30 transition-colors">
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
          Evaluate current threat levels and vulnerabilities
        </div>
        <button className="w-full bg-red-500/20 text-red-500 py-2 rounded-lg hover:bg-red-500/30 transition-colors">
          Assess Risks
        </button>
      </div>
    </div>
  );
};

export default function Home() {
  const [activeComponent, setActiveComponent] = useState<string>("home");

  const renderComponent = () => {
    switch (activeComponent) {
      case "map":
        return <MapPage />;
      case "network":
        return <NetworkPage />;
      case "alert":
        return <AlertPage />;
      case "live-cam":
        return <LiveCamPage />;
      case "actions":
        return <ActionsComponent />;
      case "analysis":
        return <AnalysisComponent />;
      default:
        return <Timeline />;
    }
  };

  return (
    <div className="w-full min-h-screen bg-[#0B0F17]">
      <Navbar onNavClick={setActiveComponent} />
      <div className="flex justify-between gap-5 items-start py-10 px-10">
        <div className="text-white">
          <div className="bg-[#1A1F2C] p-4 rounded-lg">
            <Image
              src="/drone.jpg"
              alt="Logo"
              width={500}
              height={500}
              className="w-96 h-96 object-cover rounded-lg"
            />
            <h1 className="font-bold text-xl mt-4 text-[#00E5FF]">
              DJI Mavic 3 Enterprise
            </h1>
            <p className="text-red-500 mt-2">
              Potential Risk: Spy drone Detected
            </p>
          </div>
        </div>
        <div className="holder flex-1">{renderComponent()}</div>
      </div>
    </div>
  );
}
