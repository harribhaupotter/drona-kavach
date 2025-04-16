"use client";
import dynamic from "next/dynamic";

const Map = dynamic(() => import("./MapComponent"), {
  ssr: false,
  loading: () => (
    <div className="w-full h-[600px] bg-[#1A1F2C] rounded-lg flex items-center justify-center">
      <div className="text-[#00E5FF]">Loading map...</div>
    </div>
  ),
});

export default Map;
