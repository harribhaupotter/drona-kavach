"use client";
import React, { useState } from "react";

interface CameraFeed {
  id: number;
  name: string;
  status: "online" | "offline";
  location: string;
}

const cameras: CameraFeed[] = [
  { id: 1, name: "Camera 1", status: "online", location: "North Gate" },
  { id: 2, name: "Camera 2", status: "online", location: "South Gate" },
  { id: 3, name: "Camera 3", status: "offline", location: "East Gate" },
  { id: 4, name: "Camera 4", status: "online", location: "West Gate" },
];

export default function LiveCamPage() {
  const [selectedCamera, setSelectedCamera] = useState<number | null>(null);

  return (
    <div className="space-y-6">
      <div className="bg-[#1A1F2C] p-6 rounded-lg">
        <h2 className="text-[#00E5FF] text-xl font-semibold mb-6">
          Live Camera Feeds
        </h2>

        {/* Camera Grid */}
        <div className="grid grid-cols-2 gap-4">
          {cameras.map((camera) => (
            <div
              key={camera.id}
              className={`relative bg-[#0B0F17] rounded-lg overflow-hidden ${
                selectedCamera === camera.id ? "ring-2 ring-[#00E5FF]" : ""
              }`}
              onClick={() => setSelectedCamera(camera.id)}
            >
              {/* Camera Feed (placeholder) */}
              <div className="aspect-video bg-gray-900 flex items-center justify-center">
                {camera.status === "offline" ? (
                  <div className="text-gray-500">Camera Offline</div>
                ) : (
                  <div className="relative w-full h-full">
                    {/* This would be replaced with actual video feed */}
                    <div className="absolute top-0 left-0 w-full h-full bg-[#1A1F2C] opacity-50" />
                    <div className="absolute top-4 left-4 flex items-center">
                      <div className="w-2 h-2 bg-red-500 rounded-full animate-pulse mr-2" />
                      <span className="text-sm text-white">LIVE</span>
                    </div>
                  </div>
                )}
              </div>

              {/* Camera Info */}
              <div className="p-4">
                <div className="flex items-center justify-between mb-2">
                  <h3 className="text-white font-medium">{camera.name}</h3>
                  <span
                    className={`px-2 py-1 rounded text-xs ${
                      camera.status === "online"
                        ? "bg-green-500/20 text-green-500"
                        : "bg-red-500/20 text-red-500"
                    }`}
                  >
                    {camera.status}
                  </span>
                </div>
                <p className="text-gray-400 text-sm">{camera.location}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Camera Controls */}
      <div className="bg-[#1A1F2C] p-6 rounded-lg">
        <h2 className="text-[#00E5FF] text-xl font-semibold mb-6">
          Camera Controls
        </h2>
        <div className="grid grid-cols-2 gap-4">
          <button
            className="px-4 py-2 bg-[#0B0F17] text-white rounded-lg hover:bg-gray-800 transition-colors"
            disabled={!selectedCamera}
          >
            Pan Left
          </button>
          <button
            className="px-4 py-2 bg-[#0B0F17] text-white rounded-lg hover:bg-gray-800 transition-colors"
            disabled={!selectedCamera}
          >
            Pan Right
          </button>
          <button
            className="px-4 py-2 bg-[#0B0F17] text-white rounded-lg hover:bg-gray-800 transition-colors"
            disabled={!selectedCamera}
          >
            Tilt Up
          </button>
          <button
            className="px-4 py-2 bg-[#0B0F17] text-white rounded-lg hover:bg-gray-800 transition-colors"
            disabled={!selectedCamera}
          >
            Tilt Down
          </button>
        </div>
      </div>
    </div>
  );
}
