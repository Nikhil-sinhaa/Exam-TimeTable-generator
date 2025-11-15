import React from 'react';
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
import AdminDashboard from './pages/AdminDashboard';
import StudentPortal from './pages/StudentPortal';
import FacultyPortal from './pages/FacultyPortal';

function App() {
  return (
    <BrowserRouter>
      <div style={{ padding: '20px', fontFamily: 'Arial' }}>
        <h1>AETIS - Exam Scheduler</h1>
        <nav>
          <Link to="/admin" style={{ margin: '0 10px' }}>Admin</Link> |
          <Link to="/student" style={{ margin: '0 10px' }}>Student</Link> |
          <Link to="/faculty" style={{ margin: '0 10px' }}>Faculty</Link>
        </nav>
        <hr />
        <Routes>
          <Route path="/admin" element={<AdminDashboard />} />
          <Route path="/student" element={<StudentPortal />} />
          <Route path="/faculty" element={<FacultyPortal />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}

export default App;
