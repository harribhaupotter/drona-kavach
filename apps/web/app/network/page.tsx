"use client";
import React from "react";
import { Line } from "react-chartjs-2";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from "chart.js";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

export default function NetworkPage() {
  const networkData = {
    labels: ["12:00", "12:05", "12:10", "12:15", "12:20", "12:25", "12:30"],
    datasets: [
      {
        label: "Network Speed (Mbps)",
        data: [85, 82, 84, 87, 83, 85, 84],
        borderColor: "#00E5FF",
        tension: 0.4,
      },
    ],
  };

  const chartOptions = {
    responsive: true,
    plugins: {
      legend: {
        position: "top" as const,
        labels: {
          color: "#fff",
        },
      },
    },
    scales: {
      y: {
        grid: {
          color: "#1f2937",
        },
        ticks: {
          color: "#fff",
        },
      },
      x: {
        grid: {
          color: "#1f2937",
        },
        ticks: {
          color: "#fff",
        },
      },
    },
  };

  return (
    <div className="space-y-6">
      {/* Network Overview */}
      <div className="bg-[#1A1F2C] p-6 rounded-lg">
        <h2 className="text-[#00E5FF] text-xl font-semibold mb-6">
          Network Overview
        </h2>
        <div className="grid grid-cols-3 gap-4 mb-6">
          <div className="bg-[#0B0F17] p-4 rounded-lg">
            <h3 className="text-gray-400 text-sm">Current Speed</h3>
            <p className="text-2xl text-white">84.2 Mbps</p>
          </div>
          <div className="bg-[#0B0F17] p-4 rounded-lg">
            <h3 className="text-gray-400 text-sm">Latency</h3>
            <p className="text-2xl text-white">12.5 ms</p>
          </div>
          <div className="bg-[#0B0F17] p-4 rounded-lg">
            <h3 className="text-gray-400 text-sm">Network Status</h3>
            <p className="text-2xl text-green-500">Secure</p>
          </div>
        </div>
        <div className="h-[300px]">
          <Line options={chartOptions} data={networkData} />
        </div>
      </div>

      {/* Security Status */}
      <div className="bg-[#1A1F2C] p-6 rounded-lg">
        <h2 className="text-[#00E5FF] text-xl font-semibold mb-6">
          Security Status
        </h2>
        <div className="space-y-4">
          <div className="flex items-center justify-between bg-[#0B0F17] p-4 rounded-lg">
            <div>
              <h3 className="text-white">Firewall Status</h3>
              <p className="text-gray-400 text-sm">
                Advanced protection enabled
              </p>
            </div>
            <span className="px-3 py-1 bg-green-500/20 text-green-500 rounded">
              Active
            </span>
          </div>
          <div className="flex items-center justify-between bg-[#0B0F17] p-4 rounded-lg">
            <div>
              <h3 className="text-white">Intrusion Detection</h3>
              <p className="text-gray-400 text-sm">Monitoring all ports</p>
            </div>
            <span className="px-3 py-1 bg-green-500/20 text-green-500 rounded">
              Active
            </span>
          </div>
          <div className="flex items-center justify-between bg-[#0B0F17] p-4 rounded-lg">
            <div>
              <h3 className="text-white">VPN Status</h3>
              <p className="text-gray-400 text-sm">Encrypted connection</p>
            </div>
            <span className="px-3 py-1 bg-green-500/20 text-green-500 rounded">
              Connected
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
