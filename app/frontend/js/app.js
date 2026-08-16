/**
 * LeaveFlow Pro - Frontend Application Engine
 * Handles State, API Communication, Real-Time Policy Simulation, and Role Switching.
 */

const API_BASE = '/api';

const state = {
    token: null,
    currentUser: null,
    users: [],
    balances: {
        paid_annual_balance: 0,
        sick_leave_balance: 0,
        comp_off_balance: 0,
        unpaid_leave_count: 0
    },
    myLeaves: [],
    pendingApprovals: [],
    auditLogs: [],
    teamSchedule: [],
    activeTab: 'my-leaves',
    simulationResult: null
};

// Initial Setup
document.addEventListener('DOMContentLoaded', async () => {
    initDateDefaults();
    await loadDemoUsers();
    setupEventListeners();
});

function initDateDefaults() {
    const today = new Date();
    const nextWeek = new Date();
    nextWeek.setDate(today.getDate() + 7);

    // Format YYYY-MM-DD
    const formatDate = (d) => d.toISOString().split('T')[0];
    
    document.getElementById('start-date').value = formatDate(nextWeek);
    const end = new Date(nextWeek);
    end.setDate(nextWeek.getDate() + 1);
    document.getElementById('end-date').value = formatDate(end);
}

async function loadDemoUsers() {
    try {
        const res = await fetch(`${API_BASE}/auth/users`);
        state.users = await res.json();
        
        const select = document.getElementById('demo-role-select');
        select.innerHTML = state.users.map(u => `
            <option value="${u.id}">${u.full_name} (${u.role.replace('_', ' ')} - ${u.department})</option>
        `).join('');

        // Default to Sarah Chen (Employee)
        const defaultUser = state.users.find(u => u.id === 4) || state.users[0];
        select.value = defaultUser.id;
        await switchUser(defaultUser.id);
    } catch (err) {
        console.error('Failed to load demo users', err);
    }
}

async function switchUser(userId) {
    try {
        const res = await fetch(`${API_BASE}/auth/switch-demo-user`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: parseInt(userId) })
        });
        const data = await res.json();
        state.token = data.access_token;
        state.currentUser = data.user;
        
        updateUserUI();
        await refreshAllData();
        runPolicySimulation();
    } catch (err) {
        console.error('Error switching persona', err);
    }
}

function updateUserUI() {
    const user = state.currentUser;
    document.getElementById('user-name').innerText = user.full_name;
    document.getElementById('user-role-tag').innerText = `${user.role} • ${user.department}`;
    document.getElementById('user-avatar-initials').innerText = user.full_name.split(' ').map(n => n[0]).join('');

    // Toggle Reviewer Inbox visibility
    const isReviewer = ['MANAGER', 'HR_ADMIN', 'VP_EXECUTIVE'].includes(user.role);
    document.getElementById('tab-approvals').style.display = isReviewer ? 'inline-block' : 'none';
    if (!isReviewer && state.activeTab === 'approvals') {
        switchTab('my-leaves');
    }
}

async function refreshAllData() {
    await Promise.all([
        fetchMyData(),
        fetchPendingApprovals(),
        fetchAuditLogs(),
        fetchTeamSchedule()
    ]);
}

async function fetchMyData() {
    if (!state.token) return;
    try {
        const res = await fetch(`${API_BASE}/leaves/my`, {
            headers: { 'Authorization': `Bearer ${state.token}` }
        });
        const data = await res.json();
        state.balances = data.balances;
        state.myLeaves = data.leaves;
        renderBalances();
        renderMyLeaves();
    } catch (err) {
        console.error(err);
    }
}

async function fetchPendingApprovals() {
    if (!state.token || !['MANAGER', 'HR_ADMIN', 'VP_EXECUTIVE'].includes(state.currentUser?.role)) return;
    try {
        const res = await fetch(`${API_BASE}/leaves/pending`, {
            headers: { 'Authorization': `Bearer ${state.token}` }
        });
        state.pendingApprovals = await res.json();
        renderPendingApprovals();
    } catch (err) {
        console.error(err);
    }
}

async function fetchAuditLogs() {
    if (!state.token) return;
    try {
        const res = await fetch(`${API_BASE}/audit/logs?limit=30`, {
            headers: { 'Authorization': `Bearer ${state.token}` }
        });
        state.auditLogs = await res.json();
        renderAuditLogs();
    } catch (err) {
        console.error(err);
    }
}

async function fetchTeamSchedule() {
    if (!state.token) return;
    try {
        const res = await fetch(`${API_BASE}/policies/department-schedule`, {
            headers: { 'Authorization': `Bearer ${state.token}` }
        });
        state.teamSchedule = await res.json();
        renderTeamSchedule();
    } catch (err) {
        console.error(err);
    }
}

function renderBalances() {
    document.getElementById('bal-paid').innerText = state.balances.paid_annual_balance.toFixed(1);
    document.getElementById('bal-sick').innerText = state.balances.sick_leave_balance.toFixed(1);
    document.getElementById('bal-comp').innerText = state.balances.comp_off_balance.toFixed(1);
    document.getElementById('bal-unpaid').innerText = state.balances.unpaid_leave_count.toFixed(1);
}

function renderMyLeaves() {
    const container = document.getElementById('my-leaves-list');
    if (!state.myLeaves || state.myLeaves.length === 0) {
        container.innerHTML = `<div style="color: var(--text-muted); padding: 1.5rem; text-align: center;">No leave requests found.</div>`;
        return;
    }

    container.innerHTML = state.myLeaves.map(leave => {
        const statusClass = `badge-${leave.status.toLowerCase().replace('_', '-')}`;
        const canCancel = ['PENDING_MANAGER', 'PENDING_HR', 'APPROVED'].includes(leave.status);

        return `
            <div class="request-item">
                <div class="request-item-top">
                    <span style="font-weight: 700;">${leave.leave_type.replace('_', ' ')}</span>
                    <span class="badge ${statusClass}">${leave.status.replace('_', ' ')}</span>
                </div>
                <div class="request-meta">
                    <span>📅 ${leave.start_date} to ${leave.end_date}</span>
                    <span>⏱️ ${leave.total_days_deducted} Days Deducted (${leave.working_days} working${leave.sandwich_penalty_days > 0 ? ` + ${leave.sandwich_penalty_days} sandwich` : ''})</span>
                </div>
                <div style="font-size: 0.85rem; color: var(--text-secondary);">
                    <strong>Reason:</strong> ${escapeHtml(leave.reason)}
                </div>
                ${leave.sandwich_penalty_days > 0 ? `
                    <div class="sandwich-badge-active">
                        🥪 Sandwich Rule Applied (+${leave.sandwich_penalty_days} weekend days deducted)
                    </div>
                ` : ''}
                ${leave.manager_comment ? `<div style="font-size: 0.8rem; color: #a5b4fc;"><strong>Manager Note:</strong> ${escapeHtml(leave.manager_comment)}</div>` : ''}
                ${leave.hr_comment ? `<div style="font-size: 0.8rem; color: #c084fc;"><strong>HR Note:</strong> ${escapeHtml(leave.hr_comment)}</div>` : ''}
                ${canCancel ? `
                    <div class="request-actions">
                        <button class="btn btn-danger btn-sm" onclick="cancelLeave(${leave.id})">Cancel Request</button>
                    </div>
                ` : ''}
            </div>
        `;
    }).join('');
}

function renderPendingApprovals() {
    const container = document.getElementById('pending-approvals-list');
    document.getElementById('approvals-count-badge').innerText = state.pendingApprovals.length;

    if (!state.pendingApprovals || state.pendingApprovals.length === 0) {
        container.innerHTML = `<div style="color: var(--text-muted); padding: 1.5rem; text-align: center;">No pending requests in your queue. 🎉</div>`;
        return;
    }

    container.innerHTML = state.pendingApprovals.map(req => {
        const isMultiTier = req.requires_hr_approval === 1;
        return `
            <div class="request-item">
                <div class="request-item-top">
                    <div class="request-employee">
                        👤 ${escapeHtml(req.employee_name)} <span style="font-size:0.75rem; color:var(--text-muted);">(${req.department})</span>
                    </div>
                    <span class="badge badge-${req.status.toLowerCase().replace('_', '-')}">${req.status.replace('_', ' ')}</span>
                </div>
                <div class="request-meta">
                    <span><strong>Type:</strong> ${req.leave_type}</span>
                    <span><strong>Duration:</strong> ${req.start_date} to ${req.end_date} (${req.total_days_deducted} days)</span>
                </div>
                <div style="font-size: 0.85rem; color: var(--text-secondary);">
                    <strong>Reason:</strong> ${escapeHtml(req.reason)}
                </div>
                ${req.sandwich_penalty_days > 0 ? `
                    <div class="sandwich-badge-active">
                        🥪 Sandwich Bridge (+${req.sandwich_penalty_days} days)
                    </div>
                ` : ''}
                ${isMultiTier ? `
                    <div class="policy-alert info" style="font-size:0.75rem; padding:0.4rem 0.6rem;">
                        ℹ️ <strong>Multi-Tier Approval Required:</strong> High duration or policy trigger.
                    </div>
                ` : ''}
                <div class="request-actions">
                    <button class="btn btn-danger btn-sm" onclick="promptAction(${req.id}, 'REJECT')">Reject</button>
                    <button class="btn btn-success btn-sm" onclick="promptAction(${req.id}, 'APPROVE')">
                        ${state.currentUser.role === 'MANAGER' && isMultiTier ? 'Approve & Escalate to HR' : 'Approve'}
                    </button>
                </div>
            </div>
        `;
    }).join('');
}

function renderTeamSchedule() {
    const container = document.getElementById('team-schedule-list');
    if (!state.teamSchedule || state.teamSchedule.length === 0) {
        container.innerHTML = `<div style="color: var(--text-muted); padding: 1rem; text-align: center;">No scheduled leaves found.</div>`;
        return;
    }
    container.innerHTML = state.teamSchedule.map(s => `
        <div style="display:flex; justify-content:space-between; padding:0.5rem 0.75rem; border-bottom:1px solid rgba(255,255,255,0.04); font-size:0.85rem;">
            <span><strong>${escapeHtml(s.employee_name)}</strong> (${s.department})</span>
            <span style="color:var(--text-muted);">${s.start_date} - ${s.end_date}</span>
            <span class="badge badge-approved">${s.leave_type.replace('_', ' ')}</span>
        </div>
    `).join('');
}

function renderAuditLogs() {
    const container = document.getElementById('audit-table-body');
    if (!state.auditLogs || state.auditLogs.length === 0) {
        container.innerHTML = `<tr><td colspan="4" style="text-align:center; color:var(--text-muted);">No audit logs yet.</td></tr>`;
        return;
    }
    container.innerHTML = state.auditLogs.map(log => `
        <tr>
            <td style="white-space:nowrap; font-size:0.75rem;">${new Date(log.timestamp).toLocaleTimeString()}</td>
            <td><strong>${escapeHtml(log.actor_name)}</strong> <span style="font-size:0.7rem; color:var(--text-muted);">(${log.actor_role})</span></td>
            <td><span class="badge badge-pending-manager" style="font-size:0.65rem;">${log.action_type}</span></td>
            <td style="font-size:0.8rem;">${escapeHtml(log.details)}</td>
        </tr>
    `).join('');
}

// Live Policy Engine Simulation
async function runPolicySimulation() {
    if (!state.currentUser) return;
    const leaveType = document.getElementById('leave-type').value;
    const startDate = document.getElementById('start-date').value;
    const endDate = document.getElementById('end-date').value;

    if (!startDate || !endDate || endDate < startDate) return;

    try {
        const res = await fetch(`${API_BASE}/leaves/calculate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${state.token}`
            },
            body: JSON.stringify({
                employee_id: state.currentUser.id,
                leave_type: leaveType,
                start_date: startDate,
                end_date: endDate
            })
        });

        if (res.ok) {
            const data = await res.json();
            state.simulationResult = data;
            renderSimulationBox(data);
        }
    } catch (err) {
        console.error('Simulation failed', err);
    }
}

function renderSimulationBox(res) {
    const box = document.getElementById('simulation-output-box');
    const submitBtn = document.getElementById('submit-leave-btn');

    let alertsHtml = '';
    if (res.sandwich_rule_applied) {
        alertsHtml += `
            <div class="sandwich-badge-active">
                🥪 <strong>Sandwich Rule Applied:</strong> Bridges ${res.penalty_days} weekend days. Total deduction: ${res.total_deduction} days.
            </div>
        `;
    }

    if (res.requires_hr_escalation) {
        alertsHtml += `
            <div class="policy-alert info">
                🏛️ <strong>Multi-Tier Approval Triggered:</strong> ${res.escalation_reasons.join(', ')}. Requires Secondary HR/VP Sign-off.
            </div>
        `;
    }

    if (res.warnings && res.warnings.length > 0) {
        alertsHtml += res.warnings.map(w => `
            <div class="policy-alert warning">⚠️ ${escapeHtml(w)}</div>
        `).join('');
    }

    if (res.violations && res.violations.length > 0) {
        alertsHtml += res.violations.map(v => `
            <div class="policy-alert violation">🚫 ${escapeHtml(v)}</div>
        `).join('');
        submitBtn.disabled = true;
    } else {
        submitBtn.disabled = false;
    }

    box.innerHTML = `
        <div class="policy-calc-row">
            <span>Standard Working Days:</span>
            <strong>${res.working_days} Days</strong>
        </div>
        <div class="policy-calc-row">
            <span>Sandwich Weekend Penalty:</span>
            <strong style="color: ${res.penalty_days > 0 ? '#fbbf24' : 'var(--text-muted)'};">+${res.penalty_days} Days</strong>
        </div>
        <div class="policy-calc-row" style="border-top:1px solid var(--border-subtle); padding-top:0.4rem;">
            <span>Total Balance Deduction:</span>
            <strong style="color:var(--primary-light); font-size:1.1rem;">${res.total_deduction} Days</strong>
        </div>
        ${alertsHtml}
    `;
}

// Event Listeners & Actions
function setupEventListeners() {
    document.getElementById('demo-role-select').addEventListener('change', (e) => switchUser(e.target.value));

    ['start-date', 'end-date', 'leave-type'].forEach(id => {
        document.getElementById(id).addEventListener('change', runPolicySimulation);
    });

    document.getElementById('leave-apply-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const leaveType = document.getElementById('leave-type').value;
        const startDate = document.getElementById('start-date').value;
        const endDate = document.getElementById('end-date').value;
        const reason = document.getElementById('leave-reason').value;
        const hasMedical = document.getElementById('has-medical-cert').checked;
        const isEmergency = document.getElementById('is-emergency').checked;

        try {
            const res = await fetch(`${API_BASE}/leaves/apply`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${state.token}`
                },
                body: JSON.stringify({
                    leave_type: leaveType,
                    start_date: startDate,
                    end_date: endDate,
                    reason: reason,
                    has_medical_certificate: hasMedical,
                    is_emergency: isEmergency
                })
            });

            if (res.ok) {
                alert('✅ Leave request submitted successfully into workflow!');
                document.getElementById('leave-reason').value = '';
                await refreshAllData();
                runPolicySimulation();
            } else {
                const err = await res.json();
                const detailMsg = err.detail?.violations ? err.detail.violations.join('\n') : (err.detail?.message || JSON.stringify(err.detail));
                alert(`❌ Application Rejected by Policy Engine:\n\n${detailMsg}`);
            }
        } catch (err) {
            alert(`Error: ${err.message}`);
        }
    });
}

async function promptAction(leaveId, action) {
    const comment = prompt(`Enter ${action} comment / feedback:`, action === 'APPROVE' ? 'Approved, coverage verified.' : 'Rejected due to department schedule constraints.');
    if (comment === null) return;

    try {
        const res = await fetch(`${API_BASE}/leaves/${leaveId}/action`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${state.token}`
            },
            body: JSON.stringify({ action: action, comment: comment })
        });
        if (res.ok) {
            const data = await res.json();
            alert(`✅ ${data.message}`);
            await refreshAllData();
        } else {
            const err = await res.json();
            alert(`❌ Action Failed: ${err.detail}`);
        }
    } catch (err) {
        alert(err.message);
    }
}

async function cancelLeave(leaveId) {
    if (!confirm('Are you sure you want to cancel this leave request? Your balance will be refunded immediately.')) return;
    try {
        const res = await fetch(`${API_BASE}/leaves/${leaveId}/cancel`, {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${state.token}` }
        });
        if (res.ok) {
            alert('✅ Leave cancelled and balance restored.');
            await refreshAllData();
            runPolicySimulation();
        } else {
            const err = await res.json();
            alert(`❌ Error: ${err.detail}`);
        }
    } catch (err) {
        alert(err.message);
    }
}

function switchTab(tab) {
    state.activeTab = tab;
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.getElementById(`tab-${tab}`).classList.add('active');

    document.getElementById('view-my-leaves').style.display = tab === 'my-leaves' ? 'block' : 'none';
    document.getElementById('view-approvals').style.display = tab === 'approvals' ? 'block' : 'none';
    document.getElementById('view-schedule').style.display = tab === 'schedule' ? 'block' : 'none';
    document.getElementById('view-audit').style.display = tab === 'audit' ? 'block' : 'none';
}

function escapeHtml(str) {
    if (!str) return '';
    return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
