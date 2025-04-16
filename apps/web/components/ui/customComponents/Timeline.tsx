"use client";
import React, { useState } from "react";
import { GiDeliveryDrone } from "react-icons/gi";
import {
  MdEmail,
  MdWarning,
  MdSecurity,
  MdRadioButtonChecked,
} from "react-icons/md";
import { SiDrone } from "react-icons/si";
import { FaShieldAlt, FaExclamationTriangle } from "react-icons/fa";
import Image from "next/image";

const DRONE_DATA = {
  model: "DJI Mavic 3 Enterprise",
  type: "Quadcopter",
  capabilities: ["4K Camera", "Thermal Imaging", "30x Zoom"],
  threatLevel: "High",
  neutralizationTechniques: [
    "RF Jamming",
    "GPS Spoofing",
    "Drone Catching Net",
  ],
  recommendedAction: "Immediate RF signal jamming and alert to security forces",
};

// Drone Analysis Component
const DroneAnalysis = ({ droneData }: { droneData: any }) => (
  <>
    <div className="bg-[#1A1F2C] p-4 rounded-lg">
      <div className="flex items-center gap-2 mb-4">
        <GiDeliveryDrone className="text-[#00E5FF] text-xl" />
        <h3 className="text-[#00E5FF] font-semibold">Drone Threat Analysis</h3>
      </div>
      <div className="space-y-3">
        <div className="flex justify-between items-start">
          <p className="text-white font-medium">{droneData.model}</p>
          <ThreatLevelBadge level={droneData.threatLevel} />
        </div>
        <div className="text-gray-400 text-sm">
          <p>Type: {droneData.type}</p>
          <div className="mt-2">
            <p className="text-white mb-1">Capabilities:</p>
            <ul className="list-disc list-inside">
              {droneData.capabilities.map((cap: string, i: number) => (
                <li key={i}>{cap}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>

    <div className="bg-[#1A1F2C] p-4 rounded-lg">
      <div className="flex items-center gap-2 mb-4">
        <FaShieldAlt className="text-[#00E5FF] text-xl" />
        <h3 className="text-[#00E5FF] font-semibold">
          Neutralization Strategy
        </h3>
      </div>
      <div className="space-y-3">
        <div className="text-gray-400 text-sm">
          <div className="mb-3">
            <p className="text-white mb-1">Recommended Techniques:</p>
            <ul className="list-disc list-inside">
              {droneData.neutralizationTechniques.map(
                (technique: string, i: number) => (
                  <li key={i}>{technique}</li>
                )
              )}
            </ul>
          </div>
          <div className="bg-red-500/10 p-3 rounded">
            <div className="flex items-center gap-2 text-red-500 mb-1">
              <FaExclamationTriangle />
              <p className="font-medium">Recommended Action:</p>
            </div>
            <p className="text-white text-sm">{droneData.recommendedAction}</p>
          </div>
        </div>
      </div>
    </div>
  </>
);

// Drone Sighting Component
const DroneSighting = () => (
  <div className="bg-[#1A1F2C] p-4 rounded-lg">
    <div className="flex items-center gap-2 mb-4">
      <GiDeliveryDrone className="text-[#00E5FF] text-xl" />
      <h3 className="text-[#00E5FF] font-semibold">Drone Sighting</h3>
    </div>
    <Image
      src="/drone.jpg"
      alt="Drone sighting"
      width={400}
      height={300}
      className="rounded-lg mb-4"
    />
    <p className="text-gray-400">
      DJI Mavic 3 Enterprise spotted near Mantralaya
    </p>
  </div>
);

// Restricted Area Component
const RestrictedArea = () => (
  <div className="bg-[#1A1F2C] p-4 rounded-lg">
    <div className="flex items-center gap-2 mb-4">
      <MdWarning className="text-[#00E5FF] text-xl" />
      <h3 className="text-[#00E5FF] font-semibold">Restricted Area Entry</h3>
    </div>
    <div className="space-y-4">
      <div>
        <p className="text-gray-400">Location</p>
        <p className="text-white">Mantralaya, Mumbai</p>
      </div>
      <div>
        <p className="text-gray-400">Coordinates</p>
        <p className="text-white">18.9290152, 72.8301206</p>
      </div>
      <div>
        <p className="text-gray-400">Altitude</p>
        <p className="text-white">150m</p>
      </div>
      <div>
        <p className="text-gray-400">Speed</p>
        <p className="text-white">45 km/h</p>
      </div>
      <div>
        <p className="text-gray-400">Direction</p>
        <p className="text-white">North-East</p>
      </div>
    </div>
  </div>
);

// Police Alert Component
const PoliceAlert = () => (
  <div className="bg-[#1A1F2C] p-4 rounded-lg">
    <div className="flex items-center gap-2 mb-4">
      <MdEmail className="text-[#00E5FF] text-xl" />
      <h3 className="text-[#00E5FF] font-semibold">Police Alert</h3>
    </div>
    <div className="space-y-4">
      <div className="bg-red-500/10 p-3 rounded">
        <p className="text-red-500 font-medium">High Priority Alert</p>
        <p className="text-white mt-2">
          Unauthorized drone activity detected in restricted airspace
        </p>
      </div>
      <div>
        <p className="text-gray-400">Location</p>
        <p className="text-white">Mantralaya, Mumbai</p>
      </div>
      <div>
        <p className="text-gray-400">Time</p>
        <p className="text-white">10:05 AM</p>
      </div>
      <div>
        <p className="text-gray-400">Status</p>
        <p className="text-white">Active</p>
      </div>
    </div>
  </div>
);

// Officer Assignment Component
const OfficerAssignment = () => (
  <div className="bg-[#1A1F2C] p-4 rounded-lg">
    <div className="flex items-center gap-2 mb-4">
      <MdSecurity className="text-[#00E5FF] text-xl" />
      <h3 className="text-[#00E5FF] font-semibold">Officer Assignment</h3>
    </div>
    <div className="flex items-center gap-4 mb-4">
      <Image
        src="/officer.jpg"
        alt="Officer"
        width={80}
        height={80}
        className="rounded-full"
      />
      <div>
        <p className="text-white font-medium">Inspector Rajesh Kumar</p>
        <p className="text-gray-400">Anti-Drone Unit</p>
      </div>
    </div>
    <div className="space-y-2">
      <p className="text-gray-400">Contact: +91 98765 43210</p>
      <p className="text-gray-400">Experience: 8 years in drone security</p>
    </div>
  </div>
);

// Drone Neutralized Component
const DroneNeutralized = () => (
  <div className="bg-[#1A1F2C] p-4 rounded-lg">
    <div className="flex items-center gap-2 mb-4">
      <MdRadioButtonChecked className="text-[#00E5FF] text-xl" />
      <h3 className="text-[#00E5FF] font-semibold">Drone Neutralized</h3>
    </div>
    <div className="space-y-4">
      <div className="bg-green-500/10 p-3 rounded">
        <p className="text-green-500 font-medium">Status: Successful</p>
        <p className="text-white mt-2">Drone safely landed and secured</p>
      </div>
      <div>
        <p className="text-gray-400">Method</p>
        <p className="text-white">RF Jamming</p>
      </div>
      <div>
        <p className="text-gray-400">Location</p>
        <p className="text-white">Mantralaya, Mumbai</p>
      </div>
      <div>
        <p className="text-gray-400">Time</p>
        <p className="text-white">10:10 AM</p>
      </div>
      <div>
        <p className="text-gray-400">Evidence</p>
        <p className="text-white">Video footage available</p>
      </div>
    </div>
  </div>
);

// Update the timelineData array
const timelineData = [
  {
    time: "10:00",
    icon: <GiDeliveryDrone className="text-red-500" />,
    event: "Drone sighted",
    component: <DroneSighting />,
  },
  {
    time: "10:02",
    icon: <MdWarning className="text-red-500" />,
    event: "Drone crosses into restricted area",
    component: <RestrictedArea />,
  },
  {
    time: "10:03",
    icon: <SiDrone className="text-red-500" />,
    event: "Fetching data About drone",
    droneData: DRONE_DATA,
    component: <DroneAnalysis droneData={DRONE_DATA} />,
  },
  {
    time: "10:05",
    icon: <MdEmail className="text-red-500" />,
    event: "Alert sent to police",
    component: <PoliceAlert />,
  },
  {
    time: "10:07",
    icon: <MdSecurity className="text-red-500" />,
    event: "Officer assigned",
    component: <OfficerAssignment />,
  },
  {
    time: "On going",
    icon: <MdRadioButtonChecked className="text-red-500 animate-pulse" />,
    event: "Drone neutralized",
  },
];

const DRONE_THREATS = [
  {
    model: "DJI Mavic 3 Enterprise",
    type: "Quadcopter",
    capabilities: ["4K Camera", "Thermal Imaging", "30x Zoom"],
    threatLevel: "High",
    neutralizationTechniques: [
      "RF Jamming",
      "GPS Spoofing",
      "Drone Catching Net",
    ],
    recommendedAction:
      "Immediate RF signal jamming and alert to security forces",
  },
  {
    model: "Custom FPV Racing Drone",
    type: "Quadcopter",
    capabilities: ["High Speed", "FPV Camera", "Long Range"],
    threatLevel: "Medium",
    neutralizationTechniques: [
      "Anti-Drone Eagles",
      "Net Guns",
      "Acoustic Detection",
    ],
    recommendedAction: "Deploy anti-drone eagles and notify forest rangers",
  },
  {
    model: "DJI Phantom 4 RTK",
    type: "Quadcopter",
    capabilities: ["RTK Positioning", "Obstacle Sensing", "4K Camera"],
    threatLevel: "Critical",
    neutralizationTechniques: [
      "Anti-Drone Laser",
      "Signal Jamming",
      "Forced Landing",
    ],
    recommendedAction: "Immediate airspace lockdown and signal jamming",
  },
];

function ThreatLevelBadge({ level }: { level: string }) {
  const colors = {
    Low: "bg-yellow-500/20 text-yellow-500",
    Medium: "bg-orange-500/20 text-orange-500",
    High: "bg-red-500/20 text-red-500",
    Critical: "bg-purple-500/20 text-purple-500",
  };

  return (
    <span
      className={`px-2 py-1 rounded text-xs ${
        colors[level as keyof typeof colors]
      }`}
    >
      {level}
    </span>
  );
}

// Update the Timeline component
const Timeline = () => {
  const [selectedEvent, setSelectedEvent] = useState<number | null>(null);

  return (
    <div>
      <div className="grid grid-cols-3 gap-4">
        <div className="col-span-2 w-full p-6 bg-[#0B0F17] text-white rounded-lg">
          <h2 className="text-[#00E5FF] text-2xl font-semibold mb-8">
            SECURITY CONTROL PANEL
          </h2>

          <div className="relative">
            {timelineData.map((item, index) => (
              <div
                key={index}
                className={`flex items-start mb-8 relative cursor-pointer transition-colors ${
                  selectedEvent === index ? "bg-[#1A1F2C] p-3 rounded-lg" : ""
                }`}
                onClick={() => setSelectedEvent(index)}
              >
                <div className="min-w-[80px] text-gray-400">{item.time}</div>

                <div className="relative">
                  {index !== timelineData.length - 1 && (
                    <div className="absolute left-[15px] top-[24px] w-[2px] h-[40px] bg-gray-700" />
                  )}
                  <div className="w-8 h-8 rounded-full bg-[#1A1F2C] flex items-center justify-center">
                    {item.icon}
                  </div>
                </div>

                <div className="ml-4 pt-1">
                  <p className="text-white">{item.event}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="space-y-4 rightMostContainer">
          {selectedEvent !== null && timelineData[selectedEvent].component}
        </div>
      </div>
      <div className="max-w-7xl mx-auto space-y-8">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {DRONE_THREATS.map((threat, index) => (
            <div key={index} className="bg-[#1A1F2C] p-6 rounded-lg">
              <div className="flex items-center gap-2 mb-4">
                <GiDeliveryDrone className="text-[#00E5FF] text-xl" />
                <h3 className="text-[#00E5FF] font-semibold">
                  Drone Threat Analysis
                </h3>
              </div>
              <div className="space-y-4">
                <div className="flex justify-between items-start">
                  <p className="text-white font-medium">{threat.model}</p>
                  <ThreatLevelBadge level={threat.threatLevel} />
                </div>
                <div className="text-gray-400 text-sm">
                  <p>Type: {threat.type}</p>
                  <div className="mt-2">
                    <p className="text-white mb-1">Capabilities:</p>
                    <ul className="list-disc list-inside">
                      {threat.capabilities.map((cap, i) => (
                        <li key={i}>{cap}</li>
                      ))}
                    </ul>
                  </div>
                </div>

                <div className="pt-4 border-t border-gray-700">
                  <div className="flex items-center gap-2 mb-3">
                    <FaShieldAlt className="text-[#00E5FF] text-xl" />
                    <h4 className="text-[#00E5FF] font-semibold">
                      Neutralization Strategy
                    </h4>
                  </div>
                  <div className="text-gray-400 text-sm">
                    <div className="mb-3">
                      <p className="text-white mb-1">Recommended Techniques:</p>
                      <ul className="list-disc list-inside">
                        {threat.neutralizationTechniques.map((technique, i) => (
                          <li key={i}>{technique}</li>
                        ))}
                      </ul>
                    </div>
                    <div className="bg-red-500/10 p-3 rounded">
                      <div className="flex items-center gap-2 text-red-500 mb-1">
                        <FaExclamationTriangle />
                        <p className="font-medium">Recommended Action:</p>
                      </div>
                      <p className="text-white text-sm">
                        {threat.recommendedAction}
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Timeline;
