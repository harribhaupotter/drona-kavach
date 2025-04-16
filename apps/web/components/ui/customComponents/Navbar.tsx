import React, { useState } from "react";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import {
  FaSignal, // RF jamming
  FaGlobeAmericas, // GPS spoofing
  FaBan, // MAC blacklist
  FaBolt, // Direct energy weapon
  FaSmog, // Smoke screen
  FaNetworkWired, // Net
  FaEye, // Spy
  FaUserSecret, // Trace operator
  FaSearchPlus, // Forensic analysis
  FaFileAlt, // Incident report
  FaShieldAlt, // Security measures
  FaChartLine, // Analytics
  FaDatabase, // Data collection
  FaUserShield, // Personnel tracking
  FaExclamationTriangle, // Risk assessment
} from "react-icons/fa";
import { GiDeliveryDrone } from "react-icons/gi";
interface NavbarProps {
  onNavClick: (component: string) => void;
}

const actionItems = [
  {
    label: "RF Jamming",
    icon: <FaSignal />,
    action: () => console.log("RF Jamming activated"),
  },
  {
    label: "GPS Spoofing",
    icon: <FaGlobeAmericas />,
    action: () => console.log("GPS Spoofing activated"),
  },
  {
    label: "MAC Blacklist",
    icon: <FaBan />,
    action: () => console.log("MAC Blacklist activated"),
  },
  {
    label: "Direct Energy Weapon",
    icon: <FaBolt />,
    action: () => console.log("Direct Energy Weapon activated"),
  },
  {
    label: "Smoke Screen",
    icon: <FaSmog />,
    action: () => console.log("Smoke Screen activated"),
  },
  {
    label: "Security Drone",
    icon: <GiDeliveryDrone />,
    subItems: [
      {
        label: "Net Deployment",
        icon: <FaNetworkWired />,
        action: () => console.log("Net Drone deployed"),
      },
      {
        label: "Spy Mode",
        icon: <FaEye />,
        action: () => console.log("Spy Drone deployed"),
      },
    ],
  },
];

const analysisItems = [
  {
    label: "Trace Operator",
    icon: <FaUserSecret />,
    action: () => console.log("Trace Operator activated"),
  },
  {
    label: "Forensic Analysis",
    icon: <FaSearchPlus />,
    action: () => console.log("Forensic Analysis activated"),
  },
  {
    label: "Incident Reports",
    icon: <FaFileAlt />,
    action: () => console.log("Incident Reports opened"),
  },
  {
    label: "Security Measures",
    icon: <FaShieldAlt />,
    action: () => console.log("Security Measures opened"),
  },
  {
    label: "Threat Analytics",
    icon: <FaChartLine />,
    action: () => console.log("Threat Analytics opened"),
  },
  {
    label: "Data Collection",
    icon: <FaDatabase />,
    action: () => console.log("Data Collection opened"),
  },
  {
    label: "Personnel Tracking",
    icon: <FaUserShield />,
    action: () => console.log("Personnel Tracking opened"),
  },
  {
    label: "Risk Assessment",
    icon: <FaExclamationTriangle />,
    action: () => console.log("Risk Assessment opened"),
  },
];

const Navbar = ({ onNavClick }: NavbarProps) => {
  const [activeDropdown, setActiveDropdown] = useState<string | null>(null);

  return (
    <div className="w-full flex justify-between p-4 border-b border-gray-800 bg-[#1A1F2C] shadow-lg">
      <ol className="flex items-center space-x-6 text-gray-400 font-medium">
        <li
          className="cursor-pointer hover:text-[#00E5FF] transition-colors"
          onClick={() => onNavClick("home")}
        >
          Home
        </li>
        <li
          className="cursor-pointer hover:text-[#00E5FF] transition-colors"
          onClick={() => onNavClick("map")}
        >
          Map
        </li>
        <li
          className="cursor-pointer hover:text-[#00E5FF] transition-colors"
          onClick={() => onNavClick("network")}
        >
          Network
        </li>
        <li
          className="cursor-pointer hover:text-[#00E5FF] transition-colors"
          onClick={() => onNavClick("alert")}
        >
          Alert
        </li>
        <li
          className="cursor-pointer hover:text-[#00E5FF] transition-colors"
          onClick={() => onNavClick("live-cam")}
        >
          Live Cam
        </li>
        <li
          className="cursor-pointer hover:text-[#00E5FF] transition-colors"
          onClick={() => onNavClick("actions")}
        >
          Actions
        </li>
        <li
          className="cursor-pointer hover:text-[#00E5FF] transition-colors"
          onClick={() => onNavClick("analysis")}
        >
          Analysis
        </li>
      </ol>

      <Avatar>
        <AvatarImage src="/logo.jpg" />
        <AvatarFallback>logo</AvatarFallback>
      </Avatar>
    </div>
  );
};

export default Navbar;
