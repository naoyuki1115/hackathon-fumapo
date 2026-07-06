import React, { useState, useEffect, useRef } from 'react';

// Leaflet object declared globally (loaded via CDN)
declare const L: any;

interface LocationInfo {
  id: string;
  facility_name: string;
  floor: string;
  area_name: string;
  equipment_name: string;
  latitude?: number;
  longitude?: number;
}

interface QuestionResponse {
  question: string | null;
  options: string[];
}

interface SubmitResponse {
  status: string;
  id: string;
  message: string;
}

interface FumanDetail {
  id: string;
  user_id?: string;
  location_id?: string;
  source_type: string;
  raw_text: str;
  symptoms: {
    question?: string;
    answer?: string;
  };
  cluster_status: string;
  business_category?: string;
  submitted_at: string;
  facility_name?: string;
  floor?: string;
  area_name?: string;
  equipment_name?: string;
  resolution_text?: string;
  execution_result?: string;
}

interface ResolutionIdea {
  id: string;
  issue_id: string;
  idea_text: string;
  proposer_name: string;
  leader_user_id?: string;
  leader_name?: string;
  status: string; // PROPOSED, ASSIGNED, COMPLETED
  created_at: string;
}

interface CommonIssue {
  id: string;
  title: string;
  priority_score: number;
  symptoms_summary: string;
  root_cause_analysis: {
    why1?: string;
    why2?: string;
    why3?: string;
    why4?: string;
    why5?: string;
  };
  suggested_actions: string[];
  status: string; // OPEN, IN_PROGRESS, RESOLVED
  leader_user_id?: string;
  leader_name?: string;
  updated_at: string;
  fuman_submissions?: FumanDetail[];
  ideas?: ResolutionIdea[];
}

interface MapPoint {
  location_id: string;
  facility_name: string;
  floor: string;
  area_name: string;
  equipment_name: string;
  latitude: number;
  longitude: number;
  issue_count: number;
  complaint_count: number;
  issues: {
    id: string;
    title: string;
    status: string;
  }[];
}

const DEFAULT_LOCATIONS = [
  { id: 'LOC-001', label: 'HQ Main Office - 4F Main Copier/Scanner' },
  { id: 'LOC-002', label: 'HQ Main Office - 2F Projector System' },
  { id: 'LOC-003', label: 'Osaka Branch Office - 1F Vending Machine C' },
  { id: 'LOC-004', label: 'Yokohama Factory - 3F HVAC Control Panel B' },
  { id: 'LOC-005', label: 'HQ Main Office - B1F EV Charger Station 1' }
];

function App() {
  // Main view navigation: 'post' (Submit complaints) or 'dashboard' (Planner view)
  const [view, setView] = useState<'post' | 'dashboard'>('post');
  
  // Dashboard view mode: 'list' (Common Issues List) or 'map' (Leaflet map location pins)
  const [dashboardView, setDashboardView] = useState<'list' | 'map'>('list');
  const [selectedIssueId, setSelectedIssueId] = useState<string | null>(null);

  // Complaints form states
  const [step, setStep] = useState<'input' | 'clarifying' | 'completed'>('input');
  const [locationId, setLocationId] = useState<string>('');
  const [locationInfo, setLocationInfo] = useState<LocationInfo | null>(null);
  const [rawText, setRawText] = useState<string>('');
  const [question, setQuestion] = useState<string | null>(null);
  const [options, setOptions] = useState<string[]>([]);
  const [selectedOption, setSelectedOption] = useState<string | null>(null);
  const [submissionId, setSubmissionId] = useState<string | null>(null);

  // Dashboard API data states
  const [issues, setIssues] = useState<CommonIssue[]>([]);
  const [selectedIssue, setSelectedIssue] = useState<CommonIssue | null>(null);
  const [mapPoints, setMapPoints] = useState<MapPoint[]>([]);

  // Resolution Idea creation states
  const [newIdeaText, setNewIdeaText] = useState<string>('');
  const [newProposerName, setNewProposerName] = useState<string>('');
  
  // UX states
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const mapRef = useRef<any>(null);

  // Initialize location_id from URL query params
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const locId = params.get('location_id') || 'LOC-001';
    setLocationId(locId);
  }, []);

  // Fetch location details when locationId changes
  useEffect(() => {
    if (!locationId || view !== 'post') return;

    const fetchLocation = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await fetch(`/api/locations/${locationId}`);
        if (!res.ok) {
          throw new Error(`Failed to fetch location: ${res.statusText}`);
        }
        const data = await res.json();
        setLocationInfo(data);
      } catch (err: any) {
        setError(err.message || 'ロケーション情報の取得に失敗しました。');
      } finally {
        setLoading(false);
      }
    };

    fetchLocation();
  }, [locationId, view]);

  // Fetch common issues when switching to dashboard list view
  useEffect(() => {
    if (view !== 'dashboard' || selectedIssueId) return;

    const fetchIssues = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await fetch('/api/dashboard/issues');
        if (!res.ok) {
          throw new Error('共通課題の取得に失敗しました。');
        }
        const data = await res.json();
        setIssues(data);
      } catch (err: any) {
        setError(err.message || '共通課題の取得中にエラーが発生しました。');
      } finally {
        setLoading(false);
      }
    };

    const fetchMapPoints = async () => {
      try {
        const res = await fetch('/api/dashboard/map-points');
        if (res.ok) {
          const data = await res.json();
          setMapPoints(data);
        }
      } catch (err) {
        console.error('地図データの取得に失敗しました:', err);
      }
    };

    fetchIssues();
    fetchMapPoints();
  }, [view, selectedIssueId]);

  // Fetch detailed common issue (drilldown) when selectedIssueId changes
  useEffect(() => {
    if (!selectedIssueId) {
      setSelectedIssue(null);
      return;
    }

    const fetchIssueDetail = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await fetch(`/api/dashboard/issues/${selectedIssueId}`);
        if (!res.ok) {
          throw new Error('共通課題詳細の取得に失敗しました。');
        }
        const data = await res.json();
        setSelectedIssue(data);
      } catch (err: any) {
        setError(err.message || '共通課題詳細の取得中にエラーが発生しました。');
      } finally {
        setLoading(false);
      }
    };

    fetchIssueDetail();
  }, [selectedIssueId]);

  // Leaflet map initialization
  useEffect(() => {
    if (view !== 'dashboard' || dashboardView !== 'map' || selectedIssueId) {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
      return;
    }

    const mapContainer = document.getElementById('map');
    if (!mapContainer || mapRef.current) return;

    // Initialize map focused on Japan
    const map = L.map('map').setView([35.6812, 139.7671], 6);
    mapRef.current = map;

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    // Render location marker pins
    mapPoints.forEach((point) => {
      if (point.latitude && point.longitude) {
        const marker = L.marker([point.latitude, point.longitude]).addTo(map);
        
        let popupHtml = `
          <div style="font-family: sans-serif; min-width: 220px; padding: 4px;">
            <h4 style="margin: 0 0 6px 0; color: #1e3a8a; font-size: 0.95rem; border-bottom: 2px solid #e2e8f0; padding-bottom: 4px;">
              📍 ${point.facility_name} ${point.floor}
            </h4>
            <p style="margin: 4px 0; font-size: 0.8rem; color: #475569;">
              <strong>エリア:</strong> ${point.area_name}<br/>
              <strong>設備名:</strong> ${point.equipment_name}<br/>
              <strong>不満報告数:</strong> <span style="color: #ef4444; font-weight: bold;">${point.complaint_count}</span> 件
            </p>
            <div style="margin-top: 8px; border-top: 1px solid #e2e8f0; padding-top: 8px;">
              <strong style="font-size: 0.8rem; color: #1e3a8a; display: block; margin-bottom: 4px;">発生している共通課題:</strong>
              <ul style="margin: 0; padding-left: 16px; font-size: 0.75rem; color: #2563eb;">
        `;

        if (point.issues && point.issues.length > 0) {
          point.issues.forEach((issue) => {
            popupHtml += `
              <li style="margin-bottom: 6px;">
                <a href="#" class="map-issue-link" data-issue-id="${issue.id}" style="color: #2563eb; text-decoration: none; font-weight: 600; hover: text-decoration: underline;">
                  ${issue.title}
                </a> 
                <span style="font-size: 0.7rem; padding: 1px 4px; border-radius: 4px; font-weight: bold; background: ${
                  issue.status === 'RESOLVED' ? '#d1fae5; color: #065f46;' : issue.status === 'IN_PROGRESS' ? '#fef3c7; color: #92400e;' : '#fee2e2; color: #991b1b;'
                }">
                  ${issue.status}
                </span>
              </li>
            `;
          });
        } else {
          popupHtml += `<li style="color: #94a3b8; list-style-type: none; margin-left: -16px;">(共通課題化された不満はありません)</li>`;
        }

        popupHtml += `
              </ul>
            </div>
          </div>
        `;

        marker.bindPopup(popupHtml);

        marker.on('popupopen', () => {
          const links = document.querySelectorAll('.map-issue-link');
          links.forEach((link) => {
            link.addEventListener('click', (e: any) => {
              e.preventDefault();
              const issueId = e.target.getAttribute('data-issue-id');
              if (issueId) {
                setSelectedIssueId(issueId);
              }
            });
          });
        });
      }
    });

    // Fit map bounds to show all markers
    if (mapPoints.length > 0) {
      const validPoints = mapPoints.filter(p => p.latitude && p.longitude);
      if (validPoints.length > 0) {
        const bounds = L.latLngBounds(validPoints.map(p => [p.latitude, p.longitude]));
        map.fitBounds(bounds, { padding: [40, 40] });
      }
    }
  }, [view, dashboardView, selectedIssueId, mapPoints]);

  // Handle manual location change for debugging
  const handleLocationChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const nextLocId = e.target.value;
    setLocationId(nextLocId);
    const newUrl = `${window.location.pathname}?location_id=${nextLocId}`;
    window.history.pushState({ path: newUrl }, '', newUrl);
  };

  // Step 1: Submit raw text to retrieve clarifying question or submit directly
  const handleFumanNext = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rawText.trim()) return;

    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/api/fuman/questions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          raw_text: rawText,
          location_id: locationId || null
        })
      });

      if (!res.ok) {
        throw new Error('逆質問の生成に失敗しました。');
      }

      const data: QuestionResponse = await res.json();

      if (data.question && data.options && data.options.length > 0) {
        setQuestion(data.question);
        setOptions(data.options);
        setStep('clarifying');
      } else {
        await submitDirectly();
      }
    } catch (err: any) {
      setError(err.message || 'エラーが発生しました。');
    } finally {
      setLoading(false);
    }
  };

  // Helper to submit directly if no clarifying question is generated
  const submitDirectly = async () => {
    try {
      const res = await fetch('/api/fuman/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          raw_text: rawText,
          location_id: locationId || null,
          user_id: 'USER-TEST',
          source_type: 'FUMAPO'
        })
      });

      if (!res.ok) {
        throw new Error('不満の投稿に失敗しました。');
      }

      const data: SubmitResponse = await res.json();
      setSubmissionId(data.id);
      setStep('completed');
    } catch (err: any) {
      setError(err.message || '直接投稿中にエラーが発生しました。');
    }
  };

  // Step 2: Submit with selected option
  const handleFumanSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedOption) return;

    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/api/fuman/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          raw_text: rawText,
          location_id: locationId || null,
          user_id: 'USER-TEST',
          question: question,
          selected_option: selectedOption,
          source_type: 'FUMAPO'
        })
      });

      if (!res.ok) {
        throw new Error('不満の登録に失敗しました。');
      }

      const data: SubmitResponse = await res.json();
      setSubmissionId(data.id);
      setStep('completed');
    } catch (err: any) {
      setError(err.message || '登録中にエラーが発生しました。');
    } finally {
      setLoading(false);
    }
  };

  // Submit Resolution Idea
  const handleIdeaSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newIdeaText.trim() || !newProposerName.trim() || !selectedIssueId) return;

    setLoading(true);
    try {
      const res = await fetch(`/api/dashboard/issues/${selectedIssueId}/ideas`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          idea_text: newIdeaText,
          proposer_name: newProposerName
        })
      });

      if (!res.ok) {
        throw new Error('解決アイデアの登録に失敗しました。');
      }

      const newIdea = await res.json();
      
      // Update local state for immediate feedback
      if (selectedIssue) {
        setSelectedIssue({
          ...selectedIssue,
          ideas: [newIdea, ...(selectedIssue.ideas || [])]
        });
      }
      setNewIdeaText('');
      setNewProposerName('');
    } catch (err: any) {
      setError(err.message || '解決アイデア提案中にエラーが発生しました。');
    } finally {
      setLoading(false);
    }
  };

  // Volunteer to run an idea (Assign Leader)
  const handleVolunteer = async (ideaId: string) => {
    const leaderNameInput = prompt("立候補するリーダーの名前を入力してください:");
    if (!leaderNameInput) return;

    setLoading(true);
    try {
      const res = await fetch(`/api/dashboard/ideas/${ideaId}/assign`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          leader_user_id: `LEADER-${Math.floor(Math.random() * 1000)}`,
          leader_name: leaderNameInput
        })
      });

      if (!res.ok) {
        throw new Error('立候補処理に失敗しました。');
      }

      const updatedIdea = await res.json();
      
      // Update state
      if (selectedIssue) {
        const updatedIdeas = (selectedIssue.ideas || []).map((idea) => 
          idea.id === ideaId ? updatedIdea : idea
        );
        setSelectedIssue({
          ...selectedIssue,
          status: selectedIssue.status === 'OPEN' ? 'IN_PROGRESS' : selectedIssue.status,
          ideas: updatedIdeas
        });
      }
    } catch (err: any) {
      setError(err.message || '立候補処理中にエラーが発生しました。');
    } finally {
      setLoading(false);
    }
  };

  // Complete an idea
  const handleCompleteIdea = async (ideaId: string) => {
    setLoading(true);
    try {
      const res = await fetch(`/api/dashboard/ideas/${ideaId}/complete`, {
        method: 'POST'
      });

      if (!res.ok) {
        throw new Error('解決完了処理に失敗しました。');
      }

      const updatedIdea = await res.json();
      
      // Update state and check if issue status changed
      if (selectedIssue) {
        const updatedIdeas = (selectedIssue.ideas || []).map((idea) => 
          idea.id === ideaId ? updatedIdea : idea
        );
        const allCompleted = updatedIdeas.every(i => i.status === 'COMPLETED');
        setSelectedIssue({
          ...selectedIssue,
          status: allCompleted ? 'RESOLVED' : selectedIssue.status,
          ideas: updatedIdeas
        });
      }
    } catch (err: any) {
      setError(err.message || '解決完了処理中にエラーが発生しました。');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setRawText('');
    setQuestion(null);
    setOptions([]);
    setSelectedOption(null);
    setSubmissionId(null);
    setStep('input');
  };

  const getProgressWidth = () => {
    if (step === 'input') return '33%';
    if (step === 'clarifying') return '66%';
    return '100%';
  };

  return (
    <div className="app-container">
      {/* Navigation Header */}
      <header className="app-header">
        <div className="logo-title">
          <span className="logo-icon">🔮</span>
          <h1>ふまぽ</h1>
        </div>
        <nav className="nav-tabs">
          <button 
            className={`nav-btn ${view === 'post' ? 'active' : ''}`}
            onClick={() => setView('post')}
          >
            📢 不満を投稿する
          </button>
          <button 
            className={`nav-btn ${view === 'dashboard' ? 'active' : ''}`}
            onClick={() => {
              setView('dashboard');
              setSelectedIssueId(null);
            }}
          >
            📊 リーダーダッシュボード
          </button>
        </nav>
      </header>

      {error && (
        <div className="quote-box error-box">
          <strong>⚠️ エラーが発生しました:</strong> {error}
          <button className="error-close-btn" onClick={() => setError(null)}>×</button>
        </div>
      )}

      {/* --- 1. SUBMIT COMPLAINTS VIEW --- */}
      {view === 'post' && (
        <main className="post-view fade-in">
          <p className="subtitle">現場の「1行の不満（症状）」をAIが可視化し、解決へ繋げます</p>

          <div className="progress-bar">
            <div className="progress-fill" style={{ width: getProgressWidth() }}></div>
          </div>

          {step === 'input' && (
            <form onSubmit={handleFumanNext} className="card">
              {locationInfo ? (
                <div className="location-badge">
                  📍 現在地: 
                  <strong>
                    {locationInfo.facility_name} {locationInfo.floor} ({locationInfo.equipment_name})
                  </strong>
                </div>
              ) : (
                loading && <div className="location-badge">ロケーション情報を取得中...</div>
              )}

              <div className="form-group">
                <label htmlFor="rawText">業務や設備での不満を教えてください（1行）</label>
                <textarea
                  id="rawText"
                  placeholder="例: 4Fのコピー機で紙がよく詰まる、エアコンの効きが悪い、など..."
                  value={rawText}
                  onChange={(e) => setRawText(e.target.value)}
                  disabled={loading}
                  required
                />
              </div>

              <button type="submit" className="btn" disabled={loading || !rawText.trim()}>
                {loading ? <div className="spinner"></div> : '不満を送信して詳細へ'}
              </button>
            </form>
          )}

          {step === 'clarifying' && (
            <form onSubmit={handleFumanSubmit} className="card">
              <div className="quote-box">
                <strong>元の不満:</strong> &ldquo;{rawText}&rdquo;
              </div>

              <div className="form-group">
                <label className="ai-question-label">🤖 AIからの深掘り質問</label>
                <p className="ai-question-text">{question}</p>

                <div className="options-grid">
                  {options.map((option, idx) => (
                    <button
                      key={idx}
                      type="button"
                      className={`option-btn ${selectedOption === option ? 'selected' : ''}`}
                      onClick={() => setSelectedOption(option)}
                      disabled={loading}
                    >
                      <span>{option}</span>
                    </button>
                  ))}
                </div>
              </div>

              <button type="submit" className="btn" disabled={loading || !selectedOption}>
                {loading ? <div className="spinner"></div> : '回答を登録して送信'}
              </button>
            </form>
          )}

          {step === 'completed' && (
            <div className="success-banner card">
              <div className="success-icon">🎉</div>
              <h2>不満の登録が完了しました</h2>
              <p style={{ color: 'hsl(var(--text-secondary))', marginTop: '12px', fontSize: '0.95rem' }}>
                あなたの声はAIが自動分類し、類似する不満と統合して「共通課題」として改善が検討されます。
              </p>

              <div className="point-badge">
                🪙 10 pt 付与されました！
              </div>

              {submissionId && (
                <p style={{ fontSize: '0.8rem', color: 'hsl(var(--text-muted))', marginBottom: '24px' }}>
                  Submission ID: {submissionId}
                </p>
              )}

              <button type="button" className="btn" onClick={handleReset}>
                新しい不満を投稿する
              </button>
            </div>
          )}

          {step === 'input' && (
            <div className="debug-section">
              <div className="debug-title">デバッグ用ロケーション切り替え (QRスキャンの代替)</div>
              <div className="select-wrapper">
                <select value={locationId} onChange={handleLocationChange} disabled={loading}>
                  {DEFAULT_LOCATIONS.map((loc) => (
                    <option key={loc.id} value={loc.id}>
                      {loc.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          )}
        </main>
      )}

      {/* --- 2. EXECUTIVE DASHBOARD VIEW --- */}
      {view === 'dashboard' && (
        <main className="dashboard-view fade-in">
          {/* Dashboard Header Navigation */}
          {!selectedIssueId && (
            <div className="dashboard-subnav">
              <div className="dashboard-description">
                <h2>全社共通課題の俯瞰・可視化ダッシュボード</h2>
                <p>AIがコサイン類似度でクラスタリングした共通課題を俯瞰し、真因分析から解決アイデアを実行します。</p>
              </div>
              <div className="view-toggle-tabs">
                <button 
                  className={`toggle-tab-btn ${dashboardView === 'list' ? 'active' : ''}`}
                  onClick={() => setDashboardView('list')}
                >
                  📝 全体課題リスト
                </button>
                <button 
                  className={`toggle-tab-btn ${dashboardView === 'map' ? 'active' : ''}`}
                  onClick={() => setDashboardView('map')}
                >
                  🗺️ ロケーション別地図表示
                </button>
              </div>
            </div>
          )}

          {loading && issues.length === 0 && <div className="loader-container"><div className="spinner"></div><p>データを読み込み中...</p></div>}

          {/* --- 2.1 COMMON ISSUES LIST VIEW --- */}
          {!selectedIssueId && dashboardView === 'list' && (
            <div className="issues-list-container">
              {issues.length === 0 ? (
                <div className="no-data-box card">
                  <p>現在、クラスタリングされた共通課題はありません。不満が投稿されるのをお待ちください。</p>
                </div>
              ) : (
                <div className="issues-grid">
                  {issues.map((issue) => (
                    <div 
                      key={issue.id} 
                      className={`issue-card card status-${issue.status.toLowerCase()}`}
                      onClick={() => setSelectedIssueId(issue.id)}
                    >
                      <div className="issue-card-header">
                        <span className={`status-badge ${issue.status.toLowerCase()}`}>
                          {issue.status === 'RESOLVED' ? '解決済み' : issue.status === 'IN_PROGRESS' ? '着手・実行中' : '未解決 (OPEN)'}
                        </span>
                        <span className="priority-badge">
                          🔥 優先度スコア: {issue.priority_score}
                        </span>
                      </div>
                      <h3>{issue.title}</h3>
                      <p className="issue-card-summary">{issue.symptoms_summary}</p>
                      
                      <div className="issue-card-footer">
                        <span className="last-updated">
                          🕒 最終更新: {new Date(issue.updated_at).toLocaleString('ja-JP')}
                        </span>
                        {issue.leader_name && (
                          <span className="issue-leader">
                            👤 担当: {issue.leader_name}
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* --- 2.2 LEAFLET MAP VIEW --- */}
          {!selectedIssueId && dashboardView === 'map' && (
            <div className="map-view-container card">
              <div id="map" style={{ width: '100%', height: '550px', borderRadius: '12px' }}></div>
              <div className="map-legend">
                <h4>凡例 / ロケーション別集約</h4>
                <p>ピンをクリックすると、その拠点で発生している課題の確認およびドリルダウン詳細画面への遷移が可能です。</p>
              </div>
            </div>
          )}

          {/* --- 2.3 COMMON ISSUE DRILLDOWN DETAIL VIEW --- */}
          {selectedIssueId && (
            <div className="issue-drilldown-container">
              {/* Back Button */}
              <button className="back-btn" onClick={() => setSelectedIssueId(null)}>
                ← 共通課題一覧に戻る
              </button>

              {loading && !selectedIssue && (
                <div className="loader-container"><div className="spinner"></div><p>詳細データを読み込み中...</p></div>
              )}

              {selectedIssue && (
                <div className="drilldown-grid">
                  {/* Left Column: Issue Summary & Symptoms submissions list */}
                  <div className="drilldown-left-col">
                    <section className="issue-summary-section card">
                      <div className="issue-summary-header">
                        <span className={`status-badge ${selectedIssue.status.toLowerCase()}`}>
                          {selectedIssue.status === 'RESOLVED' ? '解決済み' : selectedIssue.status === 'IN_PROGRESS' ? '実行中' : '未解決 (OPEN)'}
                        </span>
                        <h2>{selectedIssue.title}</h2>
                      </div>
                      <p className="issue-desc-text"><strong>概要:</strong> {selectedIssue.symptoms_summary}</p>
                      
                      {/* Toyota 5 Whys Analysis */}
                      <div className="whys-analysis-box">
                        <h4>🔧 トヨタ式 5 Whys なぜなぜ分析 (AI根本真因推論)</h4>
                        <div className="whys-flow">
                          {Object.entries(selectedIssue.root_cause_analysis).map(([key, val]) => (
                            <div key={key} className="why-step">
                              <span className="why-label">{key.toUpperCase()}:</span>
                              <span className="why-value">{val}</span>
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* Suggested Actions */}
                      <div className="suggested-actions-box">
                        <h4>💡 AI推奨初期アクション</h4>
                        <ol>
                          {selectedIssue.suggested_actions.map((action, idx) => (
                            <li key={idx}>{action}</li>
                          ))}
                        </ol>
                      </div>
                    </section>

                    {/* Left Bottom: Individual Complaints Submissions */}
                    <section className="submissions-list-section">
                      <h3>💬 紐づく個別不満のドリルダウン ({selectedIssue.fuman_submissions?.length || 0}件)</h3>
                      <p className="section-description">
                        現場から投稿された新規不満（ふまぽ）と、既存システムからインポートされた過去の解決履歴（創意工夫）が並列表示され、三者三様の解決策を比較検討できます。
                      </p>
                      
                      <div className="submissions-grid">
                        {selectedIssue.fuman_submissions?.map((submission) => (
                          <div 
                            key={submission.id} 
                            className={`submission-card card source-${submission.source_type.toLowerCase()}`}
                          >
                            <div className="submission-card-header">
                              <span className={`source-badge ${submission.source_type.toLowerCase()}`}>
                                {submission.source_type === 'SOUIKUFUU' ? '創意工夫 (過去履歴)' : 'ふまぽ (現場投稿)'}
                              </span>
                              <span className="submission-time">
                                {new Date(submission.submitted_at).toLocaleDateString('ja-JP')}
                              </span>
                            </div>

                            <p className="submission-text"><strong>不満内容:</strong> {submission.raw_text}</p>
                            
                            {submission.facility_name && (
                              <div className="submission-loc">
                                📍 {submission.facility_name} {submission.floor} ({submission.area_name} - {submission.equipment_name})
                              </div>
                            )}

                            {/* Symptoms context Q&A */}
                            {submission.symptoms && submission.symptoms.question && (
                              <div className="submission-qna">
                                <span className="qna-q">Q: {submission.symptoms.question}</span>
                                <span className="qna-a">A: {submission.symptoms.answer}</span>
                              </div>
                            )}

                            {/* [SOUIKUFUU] past solution details */}
                            {submission.source_type === 'SOUIKUFUU' && (
                              <div className="past-resolution-box">
                                <div className="resolution-method">
                                  <strong>🛠️ 過去の解決手段:</strong>
                                  <p>{submission.resolution_text || '未記載'}</p>
                                </div>
                                <div className="resolution-result">
                                  <strong>📈 実行結果・効果:</strong>
                                  <p>{submission.execution_result || '未記載'}</p>
                                </div>
                                {submission.business_category && (
                                  <div className="business-cat">
                                    📁 分類: {submission.business_category}
                                  </div>
                                )}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    </section>
                  </div>

                  {/* Right Column: Resolution Ideas & Leadership Actions */}
                  <div className="drilldown-right-col">
                    <section className="ideas-section card">
                      <h3>💡 解決アイデア & 立候補アクション</h3>
                      <p className="section-description">共通の根本課題を一括解決するための上位アイデアを提案し、実行リーダーが立候補・ステータス更新を行います。</p>

                      {/* Idea Propose Form */}
                      <form onSubmit={handleIdeaSubmit} className="idea-form">
                        <h4>新しい解決アイデアを提案する</h4>
                        <div className="form-group">
                          <input 
                            type="text" 
                            placeholder="提案者名 (例: 総務部 坂本)"
                            value={newProposerName}
                            onChange={(e) => setNewProposerName(e.target.value)}
                            required
                          />
                        </div>
                        <div className="form-group">
                          <textarea 
                            placeholder="一括解決するためのシステム的な解決手段を提案してください..."
                            value={newIdeaText}
                            onChange={(e) => setNewIdeaText(e.target.value)}
                            required
                          />
                        </div>
                        <button type="submit" className="btn small-btn" disabled={loading || !newIdeaText.trim() || !newProposerName.trim()}>
                          提案する
                        </button>
                      </form>

                      {/* Proposed Ideas List */}
                      <div className="ideas-list">
                        <h4>提案された解決アイデア一覧 ({selectedIssue.ideas?.length || 0}件)</h4>
                        {selectedIssue.ideas?.length === 0 ? (
                          <p className="no-ideas-text">現在提案されている解決アイデアはありません。最初の一歩を提案しましょう！</p>
                        ) : (
                          selectedIssue.ideas?.map((idea) => (
                            <div key={idea.id} className={`idea-card-item status-${idea.status.toLowerCase()}`}>
                              <div className="idea-item-header">
                                <span className={`idea-status-badge ${idea.status.toLowerCase()}`}>
                                  {idea.status === 'COMPLETED' ? '解決完了' : idea.status === 'ASSIGNED' ? '実行中' : 'アイデア提案中'}
                                </span>
                                <span className="proposer-info">
                                  👤 {idea.proposer_name} ( {new Date(idea.created_at).toLocaleDateString('ja-JP')} )
                                </span>
                              </div>
                              <p className="idea-text">{idea.idea_text}</p>

                              {/* Leader assignment info and buttons */}
                              <div className="idea-footer">
                                {idea.status === 'PROPOSED' && (
                                  <button 
                                    className="action-btn volunteer-btn"
                                    onClick={() => handleVolunteer(idea.id)}
                                    disabled={loading}
                                  >
                                    🙋‍♂️ この解決策に立候補する
                                  </button>
                                )}

                                {idea.status === 'ASSIGNED' && (
                                  <div className="assigned-leader-info">
                                    <div className="leader-badge">
                                      🏃‍♂️ 実行リーダー: <strong>{idea.leader_name}</strong>
                                    </div>
                                    <button 
                                      className="action-btn complete-btn"
                                      onClick={() => handleCompleteIdea(idea.id)}
                                      disabled={loading}
                                    >
                                      ✅ 解決完了にする
                                    </button>
                                  </div>
                                )}

                                {idea.status === 'COMPLETED' && (
                                  <div className="completed-leader-info">
                                    🎉 実行リーダー <strong>{idea.leader_name}</strong> のもとで解決されました！
                                  </div>
                                )}
                              </div>
                            </div>
                          ))
                        )}
                      </div>
                    </section>
                  </div>
                </div>
              )}
            </div>
          )}
        </main>
      )}
    </div>
  );
}

export default App;
