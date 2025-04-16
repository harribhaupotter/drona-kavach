"use client";
import React, { useState } from "react";
import {
  AlertDialog,
  AlertDialogContent,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogCancel,
  AlertDialogAction,
} from "@/components/ui/alert-dialog";

interface AlertLog {
  id: number;
  timestamp: string;
  type: string;
  status: string;
  location: string;
}

export default function AlertPage() {
  const [showAlert, setShowAlert] = useState(false);
  const [alertLogs, setAlertLogs] = useState<AlertLog[]>([
    {
      id: 1,
      timestamp: "2024-02-20 10:00:00",
      type: "Unauthorized Drone",
      status: "Sent",
      location: "Zone A",
    },
    {
      id: 2,
      timestamp: "2024-02-20 10:02:00",
      type: "Restricted Area Breach",
      status: "Acknowledged",
      location: "Zone B",
    },
  ]);

  const sendPoliceAlert = async () => {
    // This would integrate with your backend API
    // Example implementation:
    try {
      // const response = await fetch('/api/send-alert', {
      //   method: 'POST',
      //   body: JSON.stringify({
      //     type: 'drone_detection',
      //     location: 'Zone A',
      //     severity: 'high'
      //   })
      // });

      setAlertLogs([
        {
          id: Date.now(),
          timestamp: new Date().toISOString(),
          type: "Unauthorized Drone",
          status: "Sent",
          location: "Zone A",
        },
        ...alertLogs,
      ]);

      setShowAlert(true);
    } catch (error) {
      console.error("Failed to send alert:", error);
    }
  };

  return (
    <div className="space-y-6">
      {/* Alert Actions */}
      <div className="bg-[#1A1F2C] p-6 rounded-lg">
        <h2 className="text-[#00E5FF] text-xl font-semibold mb-6">
          Alert Actions
        </h2>
        <div className="flex gap-4">
          <button
            onClick={sendPoliceAlert}
            className="px-4 py-2 bg-red-500 hover:bg-red-600 text-white rounded-lg transition-colors"
          >
            Send Police Alert
          </button>
          <button className="px-4 py-2 bg-[#00E5FF] hover:bg-[#00c4ff] text-black rounded-lg transition-colors">
            Test Alert System
          </button>
        </div>
      </div>

      {/* Alert Logs */}
      <div className="bg-[#1A1F2C] p-6 rounded-lg">
        <h2 className="text-[#00E5FF] text-xl font-semibold mb-6">
          Alert History
        </h2>
        <div className="space-y-4">
          {alertLogs.map((log) => (
            <div
              key={log.id}
              className="flex items-center justify-between bg-[#0B0F17] p-4 rounded-lg"
            >
              <div>
                <h3 className="text-white">{log.type}</h3>
                <p className="text-gray-400 text-sm">{log.timestamp}</p>
                <p className="text-gray-400 text-sm">
                  Location: {log.location}
                </p>
              </div>
              <span
                className={`px-3 py-1 ${
                  log.status === "Sent"
                    ? "bg-yellow-500/20 text-yellow-500"
                    : "bg-green-500/20 text-green-500"
                } rounded`}
              >
                {log.status}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Alert Dialog */}
      <AlertDialog open={showAlert} onOpenChange={setShowAlert}>
        <AlertDialogContent className="bg-[#1A1F2C] text-white border-gray-800">
          <AlertDialogHeader>
            <AlertDialogTitle className="text-[#00E5FF]">
              Alert Sent Successfully
            </AlertDialogTitle>
            <AlertDialogDescription className="text-gray-400">
              The alert has been sent to the nearest police station. They will
              respond shortly.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogAction className="bg-[#00E5FF] text-black hover:bg-[#00c4ff]">
              Acknowledge
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
