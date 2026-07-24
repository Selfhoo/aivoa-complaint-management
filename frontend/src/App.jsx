import React from "react";
import { Routes, Route } from "react-router-dom";
import Header from "./components/layout/Header.jsx";
import IntakePage from "./pages/IntakePage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import ComplaintDetailPage from "./pages/ComplaintDetailPage.jsx";

export default function App() {
  return (
    <div className="min-h-screen bg-paper">
      <Header />
      <main>
        <Routes>
          <Route path="/" element={<IntakePage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/complaints/:id" element={<ComplaintDetailPage />} />
        </Routes>
      </main>
    </div>
  );
}
