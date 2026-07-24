import React from "react";
import ComplaintForm from "../components/intake/ComplaintForm.jsx";
import AIAssistantPanel from "../components/intake/AIAssistantPanel.jsx";

export default function IntakePage() {
  return (
    <div className="mx-auto grid max-w-7xl grid-cols-1 gap-6 px-6 py-8 lg:grid-cols-5">
      <div className="lg:col-span-3">
        <ComplaintForm />
      </div>
      <div className="lg:col-span-2">
        <AIAssistantPanel />
      </div>
    </div>
  );
}
