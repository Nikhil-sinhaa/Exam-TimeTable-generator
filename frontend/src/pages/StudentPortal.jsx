import React, { useEffect, useState } from 'react';
import axios from 'axios';

export default function StudentPortal() {
  const [timetable, setTimetable] = useState([]);

  useEffect(() => {
    axios.get('http://localhost:8000/student/timetable/21BCS001')
      .then(res => setTimetable(res.data))
      .catch(() => setTimetable([]));
  }, []);

  return (
    <div>
      <h2>Your Exam Timetable</h2>
      <table border="1" cellPadding="8" style={{ width: '100%', textAlign: 'center' }}>
        <thead style={{ backgroundColor: '#f0f0f0' }}>
          <tr><th>Date</th><th>Course</th><th>Time</th><th>Hall</th></tr>
        </thead>
        <tbody>
          {timetable.length === 0 ? (
            <tr><td colSpan="4">No exams scheduled</td></tr>
          ) : (
            timetable.map((exam, i) => (
              <tr key={i}>
                <td>{exam.date}</td>
                <td>{exam.course}</td>
                <td>{exam.slot === 'FN' ? '9:30–12:30' : '2:00–5:00'}</td>
                <td>{exam.hall}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
