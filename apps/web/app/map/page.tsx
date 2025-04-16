"use client";
import React, { useState, useEffect } from "react";
import {
  FaMapMarkerAlt,
  FaShieldAlt,
  FaExclamationTriangle,
} from "react-icons/fa";
import { GiDeliveryDrone } from "react-icons/gi";
import "leaflet/dist/leaflet.css";
import { divIcon } from "leaflet";
import { renderToStaticMarkup } from "react-dom/server";
import dynamic from "next/dynamic";

// Remove direct imports and keep only dynamic imports
const MapContainer = dynamic(
  () => import("react-leaflet").then((mod) => mod.MapContainer),
  { ssr: false }
);

const TileLayer = dynamic(
  () => import("react-leaflet").then((mod) => mod.TileLayer),
  { ssr: false }
);

const Marker = dynamic(
  () => import("react-leaflet").then((mod) => mod.Marker),
  { ssr: false }
);

const Popup = dynamic(() => import("react-leaflet").then((mod) => mod.Popup), {
  ssr: false,
});

const Circle = dynamic(
  () => import("react-leaflet").then((mod) => mod.Circle),
  { ssr: false }
);

// Dynamically import the custom map component
const MapComponent = dynamic(
  () => import("@/components/ui/customComponents/MapComponent"),
  { ssr: false }
);

// Import divIcon only on client side
const customMarkerIcon =
  typeof window !== "undefined"
    ? require("leaflet").divIcon({
        html: renderToStaticMarkup(
          <div className="relative">
            <FaMapMarkerAlt className="text-cyan-500 text-3xl drop-shadow-lg" />
          </div>
        ),
        className: "custom-marker",
        iconSize: [30, 30],
        iconAnchor: [15, 30],
      })
    : null;

const selectedMarkerIcon =
  typeof window !== "undefined"
    ? require("leaflet").divIcon({
        html: renderToStaticMarkup(
          <div className="relative">
            <FaMapMarkerAlt className="text-red-500 text-3xl drop-shadow-lg" />
          </div>
        ),
        className: "custom-marker",
        iconSize: [30, 30],
        iconAnchor: [15, 30],
      })
    : null;

const IMPORTANT_LOCATIONS = [
  {
    name: "Mantralaya, Mumbai",
    position: [18.9290152, 72.8301206] as [number, number],
    description: "Government Administrative Building",
    address: "Mantralaya, Nariman Point, Mumbai, Maharashtra 400032",
    radius: 1000, // meters
  },
  {
    name: "Tadoba Andhari Tiger Reserve",
    position: [20.26667, 79.4] as [number, number],
    description: "Protected Wildlife Sanctuary",
    address: "Tadoba Andhari Tiger Reserve, Maharashtra 442401",
    radius: 5000, // meters
  },
  {
    name: "Chhatrapati Shivaji Maharaj International Airport",
    position: [19.0896, 72.8656] as [number, number],
    description: "International Airport",
    address: "Mumbai International Airport, Maharashtra 400099",
    radius: 2000, // meters
  },
];

// Create a client-side only component for map bounds
const FitBoundsToMarkers = dynamic(
  () => {
    const { useMap } = require("react-leaflet");
    return Promise.resolve(() => {
      const map = useMap();
      const bounds = IMPORTANT_LOCATIONS.map((loc) => loc.position);
      map.fitBounds(bounds, { padding: [50, 50] });
      return null;
    });
  },
  { ssr: false }
);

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

export default function MapPage() {
  const [selectedLocation, setSelectedLocation] = useState<number | null>(null);

  return (
    <div className="h-screen flex flex-col">
      <div className="p-4 bg-[#0B0F17] text-white">
        <h1 className="text-2xl font-bold text-[#00E5FF]">Security Map</h1>
        {selectedLocation !== null && (
          <div className="mt-2">
            <h2 className="text-xl font-semibold">
              {IMPORTANT_LOCATIONS[selectedLocation].name}
            </h2>
            <p className="text-gray-400">
              {IMPORTANT_LOCATIONS[selectedLocation].description}
            </p>
            <p className="text-gray-400">
              {IMPORTANT_LOCATIONS[selectedLocation].address}
            </p>
          </div>
        )}
      </div>

      <div className="flex-1">
        {typeof window !== "undefined" && (
          <MapComponent>
            <FitBoundsToMarkers />
            {IMPORTANT_LOCATIONS.map((location, index) => (
              <React.Fragment key={index}>
                <Marker
                  position={location.position}
                  icon={
                    selectedLocation === index
                      ? selectedMarkerIcon
                      : customMarkerIcon
                  }
                  eventHandlers={{
                    click: () => setSelectedLocation(index),
                  }}
                >
                  <Popup>
                    <div className="text-black">
                      <h3 className="font-bold">{location.name}</h3>
                      <p>{location.description}</p>
                      <p className="text-sm text-gray-600">
                        {location.address}
                      </p>
                    </div>
                  </Popup>
                </Marker>
                <Circle
                  center={location.position}
                  radius={location.radius}
                  pathOptions={{
                    color: selectedLocation === index ? "#ef4444" : "#06b6d4",
                    fillColor:
                      selectedLocation === index ? "#ef4444" : "#06b6d4",
                    fillOpacity: 0.1,
                  }}
                />
              </React.Fragment>
            ))}
          </MapComponent>
        )}
      </div>
    </div>
  );
}
