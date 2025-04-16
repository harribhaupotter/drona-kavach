"use client";
import {
  FaSignal,
  FaGlobeAmericas,
  FaBan,
  FaBolt,
  FaSmog,
} from "react-icons/fa";
import { GiDeliveryDrone } from "react-icons/gi";
import { useState } from "react";

export default function ActionsPage() {
  const [activeAction, setActiveAction] = useState<string | null>(null);

  return (
    <div className="h-full">
      <div className="p-4 bg-[#0B0F17] text-white">
        <h1 className="text-2xl font-bold text-[#00E5FF] mb-2">
          Control Actions
        </h1>
        <p className="text-gray-400">
          Deploy countermeasures and security responses
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 p-6">
        {/* RF Jamming */}
        <div className="bg-[#1A1F2C] p-6 rounded-lg">
          <div className="flex items-center gap-3 mb-4">
            <FaSignal className="text-[#00E5FF] text-2xl" />
            <h3 className="text-[#00E5FF] text-xl font-semibold">RF Jamming</h3>
          </div>
          <div className="text-gray-400 mb-4">
            Disrupt unauthorized drone communications
          </div>
          <button
            className={`w-full ${
              activeAction === "rf-jamming"
                ? "bg-red-500 text-white"
                : "bg-red-500/20 text-red-500"
            } py-2 rounded-lg hover:bg-red-500/30 transition-colors`}
            onClick={() =>
              setActiveAction(
                activeAction === "rf-jamming" ? null : "rf-jamming"
              )
            }
          >
            {activeAction === "rf-jamming" ? "Deactivate" : "Activate Jamming"}
          </button>
        </div>

        {/* GPS Spoofing */}
        <div className="bg-[#1A1F2C] p-6 rounded-lg">
          <div className="flex items-center gap-3 mb-4">
            <FaGlobeAmericas className="text-[#00E5FF] text-2xl" />
            <h3 className="text-[#00E5FF] text-xl font-semibold">
              GPS Spoofing
            </h3>
          </div>
          <div className="text-gray-400 mb-4">
            Redirect unauthorized drones to safe zones
          </div>
          <button
            className={`w-full ${
              activeAction === "gps-spoofing"
                ? "bg-yellow-500 text-white"
                : "bg-yellow-500/20 text-yellow-500"
            } py-2 rounded-lg hover:bg-yellow-500/30 transition-colors`}
            onClick={() =>
              setActiveAction(
                activeAction === "gps-spoofing" ? null : "gps-spoofing"
              )
            }
          >
            {activeAction === "gps-spoofing"
              ? "Stop Spoofing"
              : "Initialize Spoofing"}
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
          <div className="text-gray-400 mb-4">
            Block known hostile drone signatures
          </div>
          <button
            className="w-full bg-purple-500/20 text-purple-500 py-2 rounded-lg hover:bg-purple-500/30 transition-colors"
            onClick={() => alert("MAC Blacklist Updated")}
          >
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
          <div className="text-gray-400 mb-4">
            High-powered electromagnetic pulse system
          </div>
          <button
            className={`w-full ${
              activeAction === "dew"
                ? "bg-orange-500 text-white"
                : "bg-orange-500/20 text-orange-500"
            } py-2 rounded-lg hover:bg-orange-500/30 transition-colors`}
            onClick={() =>
              setActiveAction(activeAction === "dew" ? null : "dew")
            }
          >
            {activeAction === "dew" ? "Disarm System" : "Arm System"}
          </button>
        </div>

        {/* Smoke Screen */}
        <div className="bg-[#1A1F2C] p-6 rounded-lg">
          <div className="flex items-center gap-3 mb-4">
            <FaSmog className="text-[#00E5FF] text-2xl" />
            <h3 className="text-[#00E5FF] text-xl font-semibold">
              Smoke Screen
            </h3>
          </div>
          <div className="text-gray-400 mb-4">
            Deploy visual countermeasures
          </div>
          <button
            className={`w-full ${
              activeAction === "smoke"
                ? "bg-blue-500 text-white"
                : "bg-blue-500/20 text-blue-500"
            } py-2 rounded-lg hover:bg-blue-500/30 transition-colors`}
            onClick={() =>
              setActiveAction(activeAction === "smoke" ? null : "smoke")
            }
          >
            {activeAction === "smoke" ? "Deactivate Screen" : "Deploy Screen"}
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
          <div className="text-gray-400 mb-4">
            Deploy counter-drone measures
          </div>
          <div className="space-y-2">
            <button
              className={`w-full ${
                activeAction === "net-drone"
                  ? "bg-green-500 text-white"
                  : "bg-green-500/20 text-green-500"
              } py-2 rounded-lg hover:bg-green-500/30 transition-colors`}
              onClick={() =>
                setActiveAction(
                  activeAction === "net-drone" ? null : "net-drone"
                )
              }
            >
              {activeAction === "net-drone" ? "Recall Net Drone" : "Deploy Net"}
            </button>
            <button
              className={`w-full ${
                activeAction === "spy-drone"
                  ? "bg-cyan-500 text-white"
                  : "bg-cyan-500/20 text-cyan-500"
              } py-2 rounded-lg hover:bg-cyan-500/30 transition-colors`}
              onClick={() =>
                setActiveAction(
                  activeAction === "spy-drone" ? null : "spy-drone"
                )
              }
            >
              {activeAction === "spy-drone"
                ? "Deactivate Spy Mode"
                : "Activate Spy Mode"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
