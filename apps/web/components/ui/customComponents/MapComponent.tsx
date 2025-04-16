"use client";
import dynamic from "next/dynamic";

const MapContainer = dynamic(
  () => import("react-leaflet").then((mod) => mod.MapContainer),
  { ssr: false }
);

const TileLayer = dynamic(
  () => import("react-leaflet").then((mod) => mod.TileLayer),
  { ssr: false }
);

interface MapComponentProps {
  children?: React.ReactNode;
}

const defaultProps = {
  center: [20.5937, 78.9629] as [number, number],
  zoom: 5,
  style: { height: "100%", width: "100%" },
};

const MapComponent = ({ children }: MapComponentProps) => {
  if (typeof window === "undefined") {
    return null;
  }

  return (
    <MapContainer {...defaultProps}>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {children}
    </MapContainer>
  );
};

export default MapComponent;
