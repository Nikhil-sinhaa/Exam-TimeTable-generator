import React, { useState, useEffect } from 'react';
import axios from 'axios';

const AdminDashboard = () => {
  const [selectedFile, setSelectedFile] = useState(null);
  const [fileType, setFileType] = useState('students');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState({});
  const [uploadStatus, setUploadStatus] = useState({});
  const [timetablePreview, setTimetablePreview] = useState(null);
  const [currentScheduleId, setCurrentScheduleId] = useState(null);
  const [generatingPreview, setGeneratingPreview] = useState(false);
  const [downloadingPDF, setDownloadingPDF] = useState(false);

  // Check upload status on component mount
  useEffect(() => {
    checkUploadStatus();
  }, []);

  const checkUploadStatus = async () => {
    try {
      const response = await axios.get('/admin/upload-status/');
      setUploadStatus(response.data);
    } catch (error) {
      console.error('Failed to check upload status:', error);
    }
  };

  const handleFileChange = (e) => {
    setSelectedFile(e.target.files[0]);
  };

  const handleFileTypeChange = (e) => {
    setFileType(e.target.value);
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setMessage('Please select a file');
      return;
    }

    setLoading(true);
    setMessage('');
    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const response = await axios.post(`/admin/upload/${fileType}/`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent) => {
          const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          setUploadProgress(prev => ({...prev, [fileType]: percentCompleted}));
        }
      });
      setMessage(`✅ ${response.data.message} (${response.data.rows} rows processed)`);
      setSelectedFile(null);
      // Clear file input and refresh status
      e.target.reset();
      checkUploadStatus();
    } catch (error) {
      setMessage(`❌ Upload failed: ${error.response?.data?.detail || error.message}`);
    } finally {
      setLoading(false);
      setUploadProgress(prev => ({...prev, [fileType]: 0}));
    }
  };

  const handleGeneratePreview = async (e) => {
    e.preventDefault();
    if (!startDate || !endDate) {
      setMessage('Please select start and end dates');
      return;
    }

    // Check if all required files are uploaded
    const requiredFiles = ['students', 'courses', 'faculty', 'halls'];
    const missingFiles = requiredFiles.filter(file => !uploadStatus[file]?.uploaded);
    
    if (missingFiles.length > 0) {
      setMessage(`❌ Please upload missing files: ${missingFiles.join(', ')}`);
      return;
    }

    setGeneratingPreview(true);
    setMessage('🔄 Generating timetable preview... This may take a few seconds.');
    setTimetablePreview(null);

    const formData = new FormData();
    formData.append('start_date', startDate);
    formData.append('end_date', endDate);

    try {
      const response = await axios.post('/admin/generate-preview/', formData);
      
      if (response.data.success) {
        setTimetablePreview(response.data.preview);
        setCurrentScheduleId(response.data.schedule_id);
        setMessage(response.data.message);
      } else {
        setMessage(response.data.message);
      }
    } catch (error) {
      setMessage(`❌ Preview generation failed: ${error.response?.data?.detail || error.message}`);
    } finally {
      setGeneratingPreview(false);
    }
  };

  const handleDownloadPDF = async () => {
    if (!currentScheduleId) {
      setMessage('❌ Please generate a timetable preview first');
      return;
    }

    setDownloadingPDF(true);
    setMessage('📄 Generating PDF...');

    const formData = new FormData();
    formData.append('schedule_id', currentScheduleId);

    try {
      const response = await axios.post('/admin/download-pdf/', formData, {
        responseType: 'blob',
      });
      
      // Create blob and download
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `exam_timetable_${startDate}_to_${endDate}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      
      setMessage('✅ PDF downloaded successfully!');
    } catch (error) {
      setMessage(`❌ PDF download failed: ${error.response?.data?.detail || error.message}`);
    } finally {
      setDownloadingPDF(false);
    }
  };

  const isFileUploaded = (fileType) => uploadStatus[fileType]?.uploaded;

  return (
    <div style={{ padding: '20px', maxWidth: '1200px', margin: '0 auto', fontFamily: 'Arial, sans-serif' }}>
      <header style={{ textAlign: 'center', marginBottom: '40px', backgroundColor: '#2c3e50', color: 'white', padding: '20px', borderRadius: '8px' }}>
        <h1 style={{ margin: 0 }}>AETIS - Exam Timetable System</h1>
        <p style={{ margin: '10px 0 0 0', opacity: 0.9 }}>Admin Dashboard</p>
      </header>
      
      {/* Upload Status */}
      <section style={{ marginBottom: '30px', padding: '15px', backgroundColor: '#f8f9fa', borderRadius: '8px' }}>
        <h3 style={{ marginBottom: '15px', color: '#495057' }}>📊 Upload Status</h3>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '15px' }}>
          {['students', 'courses', 'faculty', 'halls'].map((fileType) => (
            <div key={fileType} style={{ 
              padding: '15px', 
              backgroundColor: isFileUploaded(fileType) ? '#d4edda' : '#f8d7da',
              border: `1px solid ${isFileUploaded(fileType) ? '#c3e6cb' : '#f5c6cb'}`,
              borderRadius: '4px',
              textAlign: 'center'
            }}>
              <div style={{ fontWeight: 'bold', textTransform: 'capitalize' }}>
                {fileType}
              </div>
              <div style={{ fontSize: '14px', color: isFileUploaded(fileType) ? '#155724' : '#721c24' }}>
                {isFileUploaded(fileType) ? 
                  `✅ ${uploadStatus[fileType]?.rows} rows` : 
                  '❌ Not uploaded'}
              </div>
            </div>
          ))}
        </div>
      </section>
      
      {/* File Upload Section */}
      <section style={{ marginBottom: '40px', padding: '25px', border: '1px solid #bdc3c7', borderRadius: '8px', backgroundColor: 'white', boxShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>
        <h2 style={{ color: '#2c3e50', marginBottom: '20px' }}>📁 Upload Excel Files</h2>
        <form onSubmit={handleUpload}>
          <div style={{ marginBottom: '20px' }}>
            <label style={{ display: 'block', marginBottom: '8px', fontWeight: 'bold', color: '#34495e' }}>
              Select File Type: 
            </label>
            <select 
              value={fileType} 
              onChange={handleFileTypeChange}
              style={{ padding: '10px', width: '100%', maxWidth: '300px', border: '1px solid #bdc3c7', borderRadius: '4px' }}
            >
              <option value="students">Students</option>
              <option value="courses">Courses</option>
              <option value="faculty">Faculty</option>
              <option value="halls">Halls</option>
            </select>
          </div>
          
          <div style={{ marginBottom: '20px' }}>
            <label style={{ display: 'block', marginBottom: '8px', fontWeight: 'bold', color: '#34495e' }}>
              Select Excel File (.xlsx): 
            </label>
            <input 
              type="file" 
              onChange={handleFileChange} 
              accept=".xlsx,.xls"
              style={{ padding: '10px', width: '100%', maxWidth: '400px', border: '1px solid #bdc3c7', borderRadius: '4px' }}
              required
            />
          </div>

          {uploadProgress[fileType] > 0 && (
            <div style={{ marginBottom: '15px', width: '100%', maxWidth: '400px' }}>
              <div style={{ background: '#ecf0f1', borderRadius: '4px', overflow: 'hidden' }}>
                <div 
                  style={{ 
                    background: '#3498db', 
                    height: '20px', 
                    width: `${uploadProgress[fileType]}%`,
                    transition: 'width 0.3s ease',
                    textAlign: 'center',
                    color: 'white',
                    fontSize: '12px',
                    lineHeight: '20px'
                  }}
                >
                  {uploadProgress[fileType]}%
                </div>
              </div>
            </div>
          )}

          <button 
            type="submit" 
            disabled={loading}
            style={{ 
              padding: '12px 30px', 
              backgroundColor: loading ? '#95a5a6' : '#3498db',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: loading ? 'not-allowed' : 'pointer',
              fontSize: '16px',
              fontWeight: 'bold'
            }}
          >
            {loading ? '📤 Uploading...' : '📤 Upload File'}
          </button>
        </form>
      </section>

      {/* Timetable Generation Section */}
      <section style={{ marginBottom: '40px', padding: '25px', border: '1px solid #bdc3c7', borderRadius: '8px', backgroundColor: 'white', boxShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>
        <h2 style={{ color: '#2c3e50', marginBottom: '20px' }}>📊 Generate Exam Timetable</h2>
        <form onSubmit={handleGeneratePreview}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '20px' }}>
            <div>
              <label style={{ display: 'block', marginBottom: '8px', fontWeight: 'bold', color: '#34495e' }}>
                Start Date: 
              </label>
              <input 
                type="date" 
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                style={{ padding: '10px', width: '100%', border: '1px solid #bdc3c7', borderRadius: '4px' }}
                required
              />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: '8px', fontWeight: 'bold', color: '#34495e' }}>
                End Date: 
              </label>
              <input 
                type="date" 
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                style={{ padding: '10px', width: '100%', border: '1px solid #bdc3c7', borderRadius: '4px' }}
                required
              />
            </div>
          </div>
          
          <div style={{ display: 'flex', gap: '15px', flexWrap: 'wrap' }}>
            <button 
              type="submit" 
              disabled={generatingPreview}
              style={{ 
                padding: '12px 30px', 
                backgroundColor: generatingPreview ? '#95a5a6' : '#f39c12',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: generatingPreview ? 'not-allowed' : 'pointer',
                fontSize: '16px',
                fontWeight: 'bold'
              }}
            >
              {generatingPreview ? '⏳ Generating Preview...' : '👁️ Generate Preview'}
            </button>

            {timetablePreview && (
              <button 
                type="button"
                onClick={handleDownloadPDF}
                disabled={downloadingPDF || !currentScheduleId}
                style={{ 
                  padding: '12px 30px', 
                  backgroundColor: downloadingPDF ? '#95a5a6' : '#27ae60',
                  color: 'white',
                  border: 'none',
                  borderRadius: '4px',
                  cursor: downloadingPDF ? 'not-allowed' : 'pointer',
                  fontSize: '16px',
                  fontWeight: 'bold'
                }}
              >
                {downloadingPDF ? '📄 Generating PDF...' : '📥 Download PDF'}
              </button>
            )}
          </div>
        </form>
      </section>

      {/* Timetable Preview */}
      {timetablePreview && (
        <section style={{ marginBottom: '30px', padding: '25px', border: '1px solid #bdc3c7', borderRadius: '8px', backgroundColor: 'white', boxShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>
          <h2 style={{ color: '#2c3e50', marginBottom: '20px' }}>📋 Timetable Preview</h2>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '14px' }}>
              <thead>
                <tr style={{ backgroundColor: '#2c3e50', color: 'white' }}>
                  <th style={{ padding: '12px', border: '1px solid #34495e', textAlign: 'left' }}>Date</th>
                  <th style={{ padding: '12px', border: '1px solid #34495e', textAlign: 'left' }}>Course</th>
                  <th style={{ padding: '12px', border: '1px solid #34495e', textAlign: 'left' }}>Hall</th>
                  <th style={{ padding: '12px', border: '1px solid #34495e', textAlign: 'left' }}>Invigilator</th>
                  <th style={{ padding: '12px', border: '1px solid #34495e', textAlign: 'left' }}>Time Slot</th>
                  <th style={{ padding: '12px', border: '1px solid #34495e', textAlign: 'left' }}>Students</th>
                </tr>
              </thead>
              <tbody>
                {timetablePreview.map((exam, index) => (
                  <tr key={index} style={{ backgroundColor: index % 2 === 0 ? '#f8f9fa' : 'white' }}>
                    <td style={{ padding: '10px', border: '1px solid #dee2e6' }}>{exam.date}</td>
                    <td style={{ padding: '10px', border: '1px solid #dee2e6' }}>{exam.course}</td>
                    <td style={{ padding: '10px', border: '1px solid #dee2e6' }}>{exam.hall}</td>
                    <td style={{ padding: '10px', border: '1px solid #dee2e6' }}>{exam.invigilator}</td>
                    <td style={{ padding: '10px', border: '1px solid #dee2e6' }}>{exam.slot}</td>
                    <td style={{ padding: '10px', border: '1px solid #dee2e6' }}>{exam.students}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div style={{ marginTop: '15px', textAlign: 'center' }}>
            <button 
              onClick={handleDownloadPDF}
              disabled={downloadingPDF}
              style={{ 
                padding: '10px 25px', 
                backgroundColor: downloadingPDF ? '#95a5a6' : '#27ae60',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: downloadingPDF ? 'not-allowed' : 'pointer',
                fontSize: '14px',
                fontWeight: 'bold'
              }}
            >
              {downloadingPDF ? '⏳ Generating PDF...' : '📥 Download Full PDF'}
            </button>
          </div>
        </section>
      )}

      {/* Message Display */}
      {message && (
        <div style={{ 
          marginTop: '25px', 
          padding: '15px', 
          backgroundColor: message.includes('❌') ? '#f8d7da' : '#d4edda',
          border: `1px solid ${message.includes('❌') ? '#f5c6cb' : '#c3e6cb'}`,
          borderRadius: '4px',
          color: message.includes('❌') ? '#721c24' : '#155724',
          fontSize: '14px',
          lineHeight: '1.5'
        }}>
          {message}
        </div>
      )}

      {/* Instructions */}
      <section style={{ marginTop: '30px', padding: '20px', backgroundColor: '#f8f9fa', borderRadius: '8px', fontSize: '14px', color: '#6c757d' }}>
        <h3 style={{ color: '#495057', marginBottom: '15px' }}>📋 Required File Formats</h3>
        <ul style={{ textAlign: 'left', paddingLeft: '20px' }}>
          <li><strong>Students:</strong> Student_ID, Name, Registered_Course_Codes</li>
          <li><strong>Courses:</strong> Course_Code, Enrolled_Student_Count</li>
          <li><strong>Faculty:</strong> Faculty_ID</li>
          <li><strong>Halls:</strong> Hall_ID, Capacity</li>
        </ul>
        <p style={{ marginTop: '10px', fontStyle: 'italic' }}>
          Upload all required files before generating the timetable. The system uses constraint programming to optimize the schedule.
        </p>
      </section>
    </div>
  );
};

export default AdminDashboard;