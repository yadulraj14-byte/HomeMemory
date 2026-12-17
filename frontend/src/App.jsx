import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import Login from './Login';
import api from './api';
import Register from './Register';
import LandingPage from './LandingPage';
import { ConfirmDialog, ToastContainer } from './components/FeedbackUI';
import { formatApiError } from './utils/formatApiError';
import './App.css';

const VALID_ROUTES = new Set(['/', '/login', '/register', '/dashboard']);

const VALID_DASHBOARD_PAGES = new Set([
  'Overview',
  'Family',
  'My assets',
  'Maintenance',
  'Expenses',
  'Warranties',
  'Notifications',
]);

const VALID_WARRANTY_FILTERS = new Set([
  'all',
  'active',
  'expiring_soon',
  'expired',
  'no_date',
]);

const normalizeDashboardHistoryState = (state) => {
  const rawPage = state?.hmPage;
  const hmPage = VALID_DASHBOARD_PAGES.has(rawPage) ? rawPage : 'Overview';
  const rawStatus = state?.hmWarrantyStatus;
  const hmWarrantyStatus =
    hmPage === 'Warranties' && VALID_WARRANTY_FILTERS.has(rawStatus)
      ? rawStatus
      : null;
  return { hmPage, hmWarrantyStatus };
};

const EXPENSE_CATEGORY_META = {
  utilities: { label: 'Utilities', icon: '⚡', className: 'hm-exp-cat-utilities' },
  groceries: { label: 'Groceries', icon: '🛒', className: 'hm-exp-cat-groceries' },
  maintenance: { label: 'Maintenance', icon: '🔧', className: 'hm-exp-cat-maintenance' },
  repairs: { label: 'Repairs', icon: '🛠️', className: 'hm-exp-cat-repairs' },
  furniture: { label: 'Furniture', icon: '🛋️', className: 'hm-exp-cat-furniture' },
  other: { label: 'Other', icon: '📦', className: 'hm-exp-cat-other' },
};

const formatExpenseCurrency = (amount) =>
  `₹${Number(amount || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;

const formatExpenseDateDisplay = (dateStr) => {
  if (!dateStr) return 'N/A';
  const parsed = new Date(`${dateStr}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return dateStr;
  return parsed.toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
};

const normalizeRoute = (pathname) => {
  if (!pathname) return '/';
  const trimmed = pathname.length > 1 ? pathname.replace(/\/+$/, '') : pathname;
  return VALID_ROUTES.has(trimmed) ? trimmed : '/';
};

const logSafeApiError = (context, error) => {
  const statusCode = error?.response?.status;
  const message = error?.message || 'Request failed';
  console.error(`${context}${statusCode ? ` (HTTP ${statusCode})` : ''}: ${message}`);
};

// SVGs for clean, razor-sharp UI matching reference screenshot
const Icons = {
  LogoHouse: () => (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
      <polyline points="9 22 9 12 15 12 15 22" />
    </svg>
  ),
  Overview: () => (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 9.5L12 3l9 6.5V20a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 20V9.5z" />
      <path d="M9 21V12h6v9" />
    </svg>
  ),
  Family: () => (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
      <circle cx="9" cy="7" r="4" />
      <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
      <path d="M16 3.13a4 4 0 0 1 0 7.75" />
    </svg>
  ),
  Assets: () => (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
      <polyline points="3.27 6.96 12 12.01 20.73 6.96" />
      <line x1="12" y1="22.08" x2="12" y2="12" />
    </svg>
  ),
  Maintenance: () => (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />
    </svg>
  ),
  Expenses: () => (
    <span style={{ fontSize: '15px', fontWeight: 'bold' }}>₹</span>
  ),
  Warranties: () => (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
      <polyline points="9 12 11 14 15 10" />
    </svg>
  ),
  Notifications: () => (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
      <path d="M13.73 21a2 2 0 0 1-3.46 0" />
    </svg>
  ),
  Calendar: () => (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
      <line x1="16" y1="2" x2="16" y2="6" />
      <line x1="8" y1="2" x2="8" y2="6" />
      <line x1="3" y1="10" x2="21" y2="10" />
    </svg>
  ),
  Logout: () => (
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
      <polyline points="16 17 21 12 16 7" />
      <line x1="21" y1="12" x2="9" y2="12" />
    </svg>
  ),
  ChevronDown: () => (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="6 9 12 15 18 9" />
    </svg>
  ),
  ChevronRight: () => (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="9 18 15 12 9 6" />
    </svg>
  ),
  Search: () => (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="11" cy="11" r="8" />
      <line x1="21" y1="21" x2="16.65" y2="16.65" />
    </svg>
  ),
};

const navItems = [
  { name: 'Overview', icon: <Icons.Overview /> },
  { name: 'Family', icon: <Icons.Family /> },
  { name: 'My assets', icon: <Icons.Assets /> },
  { name: 'Maintenance', icon: <Icons.Maintenance /> },
  { name: 'Expenses', icon: <Icons.Expenses /> },
  { name: 'Warranties', icon: <Icons.Warranties /> },
  { name: 'Notifications', icon: <Icons.Notifications /> },
];

function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(
    () => Boolean(localStorage.getItem('access_token'))
  );
  const [checkingLogin, setCheckingLogin] = useState(true);
  const [currentPath, setCurrentPath] = useState(() => normalizeRoute(window.location.pathname));
  const [showRegister, setShowRegister] = useState(() => normalizeRoute(window.location.pathname) === '/register');
  const [authResetKey, setAuthResetKey] = useState(0);
  const [currentUser, setCurrentUser] = useState(null);
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [todayStart] = useState(() => {
    const d = new Date();
    d.setHours(0, 0, 0, 0);
    return d;
  });

  // Active navigation tab
  const [page, setPage] = useState('Overview');

  // Dashboard top product carousel
  const [topProductIndex, setTopProductIndex] = useState(0);

  // Assets and Family Members State
  const [assets, setAssets] = useState([]);
  const [assetsLoading, setAssetsLoading] = useState(false);
  const [assetsError, setAssetsError] = useState('');
  const [familyMembers, setFamilyMembers] = useState([]);
  const [familyLoading, setFamilyLoading] = useState(false);
  const [familyError, setFamilyError] = useState('');

  // Asset Modals & Forms
  const [showAdd, setShowAdd] = useState(false);
  const [newAsset, setNewAsset] = useState('');
  const [newAssetCategory, setNewAssetCategory] = useState('electronics');
  const [newAssetBrand, setNewAssetBrand] = useState('');
  const [newAssetPurchaseDate, setNewAssetPurchaseDate] = useState('');
  const [newAssetPurchasePrice, setNewAssetPurchasePrice] = useState('');
  const [newAssetWarrantyExpiry, setNewAssetWarrantyExpiry] = useState('');
  const [newAssetNotes, setNewAssetNotes] = useState('');
  const [newAssetOwnershipType, setNewAssetOwnershipType] = useState('personal');
  const [newAssetOwner, setNewAssetOwner] = useState('');
  const [newAssetPurchasedBy, setNewAssetPurchasedBy] = useState('');

  const [editingAsset, setEditingAsset] = useState(null);
  const [editAssetForm, setEditAssetForm] = useState({
    name: '',
    category: 'electronics',
    brand: '',
    ownership_type: 'personal',
    owner: '',
    purchased_by: '',
    purchase_date: '',
    purchase_price: '',
    warranty_expiry: '',
    notes: '',
  });

  // Filter & Search
  const [search, setSearch] = useState('');
  const [selectedMember, setSelectedMember] = useState('All');

  // Maintenance Tasks
  const [tasks, setTasks] = useState([]);
  const [maintenanceLoading, setMaintenanceLoading] = useState(false);
  const [maintenanceError, setMaintenanceError] = useState('');
  const [maintSearch, setMaintSearch] = useState('');
  const [maintStatusFilter, setMaintStatusFilter] = useState('all');
  const [collapsedAssetGroups, setCollapsedAssetGroups] = useState({});
  const [showAddMaintenance, setShowAddMaintenance] = useState(false);
  const [maintenanceForm, setMaintenanceForm] = useState({
    asset: '',
    title: '',
    description: '',
    due_date: '',
    cost: '',
  });
  const [maintenanceSaving, setMaintenanceSaving] = useState(false);
  const [maintenanceFormError, setMaintenanceFormError] = useState('');
  const [editingMaintenance, setEditingMaintenance] = useState(null);
  const [editMaintenanceForm, setEditMaintenanceForm] = useState({
    asset: '',
    title: '',
    description: '',
    due_date: '',
    cost: '',
    status: 'pending',
  });

  // Expenses
  const [expenses, setExpenses] = useState([]);
  const [expensesLoading, setExpensesLoading] = useState(false);
  const [expensesError, setExpensesError] = useState('');
  const [expenseSearch, setExpenseSearch] = useState('');
  const [expenseCategoryFilter, setExpenseCategoryFilter] = useState('all');
  const [expensePayerFilter, setExpensePayerFilter] = useState('all');
  const [expenseSort, setExpenseSort] = useState('newest');
  const [expenseSaving, setExpenseSaving] = useState(false);
  const [showAddExpense, setShowAddExpense] = useState(false);
  const [newExpense, setNewExpense] = useState({
    title: '',
    category: 'utilities',
    amount: '',
    expense_date: '',
    description: '',
    paid_by: '',
  });
  const [editingExpense, setEditingExpense] = useState(null);
  const [editExpenseForm, setEditExpenseForm] = useState({
    title: '',
    category: 'utilities',
    amount: '',
    expense_date: '',
    description: '',
    paid_by: '',
  });
  // Warranties
  const [warrantySearch, setWarrantySearch] = useState('');
  const [warrantyStatusFilter, setWarrantyStatusFilter] = useState('all');

  // Notifications
  const [notifications, setNotifications] = useState([]);
  const [notificationsLoading, setNotificationsLoading] = useState(false);
  const [notificationsError, setNotificationsError] = useState('');

  // Family Setup & Invitations
  const [newFamilyName, setNewFamilyName] = useState('');
  const [familyCreateLoading, setFamilyCreateLoading] = useState(false);
  const [joinCode, setJoinCode] = useState('');
  const [joinLoading, setJoinLoading] = useState(false);
  const [joinMessage, setJoinMessage] = useState('');
  const [invitationData, setInvitationData] = useState(null);
  const [invitationLoading, setInvitationLoading] = useState(false);
  const [joinRequests, setJoinRequests] = useState([]);
  const [joinRequestsLoading, setJoinRequestsLoading] = useState(false);

  // Toast Notifications & Confirmation Dialogs
  const [toasts, setToasts] = useState([]);
  const toastTimersRef = useRef(new Map());
  const toastCounterRef = useRef(0);
  const logoutInProgressRef = useRef(false);
  const isLoggedInRef = useRef(isLoggedIn);
  const currentUserRef = useRef(currentUser);
  const currentPathRef = useRef(currentPath);
  const pageRef = useRef(page);
  const warrantyStatusFilterRef = useRef(warrantyStatusFilter);
  const [confirmDialog, setConfirmDialog] = useState(null);
  const [confirmProcessing, setConfirmProcessing] = useState(false);

  const dismissToast = useCallback((id) => {
    const timer = toastTimersRef.current.get(id);
    if (timer) {
      clearTimeout(timer);
      toastTimersRef.current.delete(id);
    }
    setToasts((prev) => prev.filter((toast) => toast.id !== id));
  }, []);

  const showToast = useCallback(
    ({ type = 'info', title, message, tag, duration = 4200 }) => {
      toastCounterRef.current += 1;
      const id = `hm-toast-${toastCounterRef.current}`;
      setToasts((prev) => [...prev.slice(-3), { id, type, title, message, tag, duration }]);

      const timer = setTimeout(() => {
        dismissToast(id);
      }, duration);
      toastTimersRef.current.set(id, timer);
    },
    [dismissToast]
  );

  useEffect(() => {
    const timers = toastTimersRef.current;
    return () => {
      timers.forEach((timer) => clearTimeout(timer));
      timers.clear();
    };
  }, []);

  const openConfirm = useCallback((options) => {
    setConfirmDialog(options);
  }, []);

  const closeConfirm = useCallback(() => {
    if (!confirmProcessing) {
      setConfirmDialog(null);
    }
  }, [confirmProcessing]);

  const handleConfirmProceed = async () => {
    if (!confirmDialog?.onConfirm) return;
    setConfirmProcessing(true);
    try {
      await confirmDialog.onConfirm();
      setConfirmDialog(null);
    } finally {
      setConfirmProcessing(false);
    }
  };

  useEffect(() => {
    isLoggedInRef.current = isLoggedIn;
    currentUserRef.current = currentUser;
    currentPathRef.current = currentPath;
    pageRef.current = page;
    warrantyStatusFilterRef.current = warrantyStatusFilter;
  }, [isLoggedIn, currentUser, currentPath, page, warrantyStatusFilter]);

  // Authentication Check on Mount
  useEffect(() => {
    let sessionExpired = false;
    try {
      if (sessionStorage.getItem('hm_session_expired') === '1') {
        sessionExpired = true;
        sessionStorage.removeItem('hm_session_expired');
      }
    } catch {
      sessionExpired = false;
    }

    const checkLogin = async () => {
      const token = localStorage.getItem('access_token');
      if (!token) {
        if (sessionExpired) {
          showToast({
            type: 'warning',
            title: 'Session Expired',
            message: 'Your session has expired. Please sign in again.',
          });
        }
        setCheckingLogin(false);
        return;
      }
      try {
        const response = await api.get('profile/');
        setCurrentUser(response.data);
        setIsLoggedIn(true);
      } catch {
        setIsLoggedIn(false);
      } finally {
        setCheckingLogin(false);
      }
    };
    checkLogin();
  }, [showToast]);

  const resetAddAssetForm = useCallback(() => {
    setNewAsset('');
    setNewAssetCategory('electronics');
    setNewAssetBrand('');
    setNewAssetPurchaseDate('');
    setNewAssetPurchasePrice('');
    setNewAssetWarrantyExpiry('');
    setNewAssetNotes('');
    setNewAssetOwnershipType('personal');
    setNewAssetOwner('');
    setNewAssetPurchasedBy('');
  }, []);

  const closeAddAssetModal = useCallback(() => {
    resetAddAssetForm();
    setShowAdd(false);
  }, [resetAddAssetForm]);

  const openAddMaintenanceModal = useCallback((preselectedAssetId = '') => {
    setMaintenanceForm({
      asset: preselectedAssetId ? String(preselectedAssetId) : '',
      title: '',
      description: '',
      due_date: '',
      cost: '',
    });
    setMaintenanceFormError('');
    setShowAddMaintenance(true);
  }, []);

  const closeAddMaintenanceModal = useCallback(() => {
    setMaintenanceForm({ asset: '', title: '', description: '', due_date: '', cost: '' });
    setMaintenanceFormError('');
    setShowAddMaintenance(false);
  }, []);

  const closeEditMaintenanceModal = useCallback(() => {
    setMaintenanceFormError('');
    setEditingMaintenance(null);
  }, []);

  const closeAddExpenseModal = useCallback(() => {
    setNewExpense({
      title: '',
      category: 'utilities',
      amount: '',
      expense_date: '',
      description: '',
      paid_by: '',
    });
    setShowAddExpense(false);
  }, []);

  const navigateTo = useCallback((targetPath, { replace = false } = {}) => {
    const nextPath = normalizeRoute(targetPath);
    if (window.location.pathname !== nextPath) {
      const nextHistoryState =
        nextPath === '/dashboard'
          ? {
            hmPage: pageRef.current,
            hmWarrantyStatus:
              pageRef.current === 'Warranties' ? warrantyStatusFilterRef.current : null,
          }
          : {};
      window.history[replace ? 'replaceState' : 'pushState'](nextHistoryState, '', nextPath);
    }
    setCurrentPath(nextPath);
    setShowRegister(nextPath === '/register');
    window.scrollTo({ top: 0, behavior: 'auto' });
  }, []);

  const openDashboardPage = useCallback(
    (targetPage, { warrantyStatus, clearWarrantySearch = false } = {}) => {
      const nextPage = VALID_DASHBOARD_PAGES.has(targetPage) ? targetPage : 'Overview';
      const currentDashPage = pageRef.current;
      const resolvedWarrantyStatus =
        nextPage === 'Warranties' && VALID_WARRANTY_FILTERS.has(warrantyStatus)
          ? warrantyStatus
          : nextPage === 'Warranties'
            ? warrantyStatusFilterRef.current
            : null;

      setIsSidebarOpen(false);
      if (clearWarrantySearch) {
        setWarrantySearch('');
      }
      if (nextPage === 'Warranties' && VALID_WARRANTY_FILTERS.has(warrantyStatus)) {
        setWarrantyStatusFilter(warrantyStatus);
        warrantyStatusFilterRef.current = warrantyStatus;
      }

      if (currentPathRef.current === '/dashboard') {
        const currentHistory = window.history.state;
        const isAlreadyAtTarget =
          currentDashPage === nextPage &&
          currentHistory?.hmPage === nextPage &&
          (nextPage !== 'Warranties' || currentHistory?.hmWarrantyStatus === resolvedWarrantyStatus);

        if (!isAlreadyAtTarget) {
          if (!VALID_DASHBOARD_PAGES.has(currentHistory?.hmPage)) {
            window.history.replaceState(
              {
                hmPage: currentDashPage,
                hmWarrantyStatus:
                  currentDashPage === 'Warranties' ? warrantyStatusFilterRef.current : null,
              },
              '',
              '/dashboard'
            );
          }
          window.history.pushState(
            { hmPage: nextPage, hmWarrantyStatus: resolvedWarrantyStatus },
            '',
            '/dashboard'
          );
        }
      }

      if (currentDashPage !== nextPage) {
        setPage(nextPage);
        pageRef.current = nextPage;
        window.scrollTo({ top: 0, behavior: 'auto' });
      }
    },
    []
  );

  useEffect(() => {
    const handlePopState = (event) => {
      const nextPath = normalizeRoute(window.location.pathname);
      if (window.location.pathname !== nextPath) {
        window.history.replaceState({}, '', `${nextPath}${window.location.hash || ''}`);
      }
      setCurrentPath(nextPath);
      setShowRegister(nextPath === '/register');

      if (nextPath === '/dashboard' && isLoggedInRef.current) {
        const { hmPage, hmWarrantyStatus } = normalizeDashboardHistoryState(event.state);
        setIsSidebarOpen(false);
        setPage(hmPage);
        pageRef.current = hmPage;
        if (hmPage === 'Warranties' && hmWarrantyStatus) {
          setWarrantyStatusFilter(hmWarrantyStatus);
          warrantyStatusFilterRef.current = hmWarrantyStatus;
        }
        window.scrollTo({ top: 0, behavior: 'auto' });
      }
    };
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  useEffect(() => {
    if (window.location.pathname !== currentPath) {
      window.history.replaceState({}, '', `${currentPath}${window.location.hash || ''}`);
    }
    if (checkingLogin) return undefined;
    let cancelled = false;
    if (!isLoggedIn && currentPath === '/dashboard') {
      Promise.resolve().then(() => {
        if (!cancelled) navigateTo('/login', { replace: true });
      });
    } else if (isLoggedIn && (currentPath === '/login' || currentPath === '/register')) {
      Promise.resolve().then(() => {
        if (!cancelled) navigateTo('/dashboard', { replace: true });
      });
    } else if (
      isLoggedIn &&
      currentPath === '/dashboard' &&
      !VALID_DASHBOARD_PAGES.has(window.history.state?.hmPage)
    ) {
      window.history.replaceState(
        {
          hmPage: pageRef.current,
          hmWarrantyStatus:
            pageRef.current === 'Warranties' ? warrantyStatusFilterRef.current : null,
        },
        '',
        '/dashboard'
      );
    }
    return () => {
      cancelled = true;
    };
  }, [checkingLogin, isLoggedIn, currentPath, navigateTo]);

  const handleLogin = async () => {
    const token = localStorage.getItem('access_token');
    if (!token) {
      localStorage.removeItem('refresh_token');
      setCurrentUser(null);
      setIsLoggedIn(false);
      navigateTo('/login', { replace: true });
      showToast({
        type: 'error',
        title: 'Sign-In Incomplete',
        message: 'Authentication token is missing. Please sign in again.',
      });
      return;
    }

    try {
      const response = await api.get('profile/');
      const profile = response.data;
      if (!localStorage.getItem('access_token') || !profile || !profile.id) {
        throw new Error('Could not verify your account profile.');
      }
      setCurrentUser(profile);
      setIsLoggedIn(true);
      navigateTo('/dashboard');
    } catch (error) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      setCurrentUser(null);
      setIsLoggedIn(false);
      navigateTo('/login', { replace: true });
      showToast({
        type: 'error',
        title: 'Sign-In Failed',
        message: formatApiError(
          error,
          'Could not load your profile after sign in. Please try again.'
        ),
      });
    }
  };

  const clearClientSession = useCallback(
    ({ redirectToLogin = true, replace = false } = {}) => {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      try {
        sessionStorage.removeItem('hm_session_expired');
      } catch {
        // Ignore storage unavailability
      }
      isLoggedInRef.current = false;
      currentUserRef.current = null;
      toastTimersRef.current.forEach((timer) => clearTimeout(timer));
      toastTimersRef.current.clear();
      setToasts([]);
      setConfirmDialog(null);
      setConfirmProcessing(false);
      setIsLoggedIn(false);
      setShowRegister(false);
      setAuthResetKey((prev) => prev + 1);
      setCurrentUser(null);
      setIsSidebarOpen(false);
      setPage('Overview');
      pageRef.current = 'Overview';
      setTopProductIndex(0);
      setSearch('');
      setSelectedMember('All');
      setMaintSearch('');
      setMaintStatusFilter('all');
      setCollapsedAssetGroups({});
      setExpenseSearch('');
      setExpenseCategoryFilter('all');
      setExpensePayerFilter('all');
      setExpenseSort('newest');
      setExpenseSaving(false);
      setWarrantySearch('');
      setWarrantyStatusFilter('all');
      warrantyStatusFilterRef.current = 'all';
      setAssets([]);
      setFamilyMembers([]);
      setTasks([]);
      setExpenses([]);
      setNotifications([]);
      setJoinRequests([]);
      setInvitationData(null);
      setNewFamilyName('');
      setJoinCode('');
      setJoinMessage('');
      closeAddAssetModal();
      setEditingAsset(null);
      closeAddMaintenanceModal();
      closeEditMaintenanceModal();
      closeAddExpenseModal();
      setEditingExpense(null);
      if (redirectToLogin) {
        navigateTo('/login', { replace });
      }
    },
    [
      closeAddAssetModal,
      closeAddExpenseModal,
      closeAddMaintenanceModal,
      closeEditMaintenanceModal,
      navigateTo,
    ]
  );

  // Cross-Tab Logout Synchronization
  useEffect(() => {
    const handleStorageLogoutSync = (event) => {
      if (event.storageArea && event.storageArea !== localStorage) return;
      const isTokenRemoval =
        event.key === null ||
        ((event.key === 'access_token' || event.key === 'refresh_token') &&
          event.newValue === null);

      if (!isTokenRemoval) return;
      if (!isLoggedInRef.current && !currentUserRef.current) return;

      const onProtectedRoute = currentPathRef.current === '/dashboard';
      clearClientSession({
        redirectToLogin: onProtectedRoute,
        replace: true,
      });
    };

    window.addEventListener('storage', handleStorageLogoutSync);
    return () => window.removeEventListener('storage', handleStorageLogoutSync);
  }, [clearClientSession]);

  const handleLogout = async () => {
    if (logoutInProgressRef.current) return;
    logoutInProgressRef.current = true;

    const refreshToken = localStorage.getItem('refresh_token');
    const accessToken = localStorage.getItem('access_token');

    try {
      if (refreshToken && accessToken) {
        await api.post(
          'logout/',
          { refresh: refreshToken },
          { _skipAuthRedirect: true }
        );
      }
    } catch (error) {
      logSafeApiError('Error logging out on server', error);
    } finally {
      clearClientSession({ redirectToLogin: true });
      logoutInProgressRef.current = false;
    }
  };

  // Helper to fetch assets
  const fetchAssets = useCallback(async () => {
    if (!isLoggedIn) return;
    setAssetsLoading(true);
    setAssetsError('');
    try {
      const response = await api.get('families/assets/');
      const assetList = Array.isArray(response.data)
        ? response.data
        : response.data.results || [];

      const formattedAssets = assetList.map((asset) => ({
        id: asset.id,
        name: asset.name,
        category: asset.category,
        ownershipType: asset.ownership_type,
        ownerId: asset.owner,
        purchasedById: asset.purchased_by,
        purchasedByName: asset.purchased_by_name || null,
        brand: asset.brand || '',
        price: asset.purchase_price,
        purchaseDate: asset.purchase_date,
        warrantyExpiry: asset.warranty_expiry || '',
        notes: asset.notes || '',
        owner: asset.owner_name || asset.owner_username || 'Family member',
        ownerUsername: (asset.owner_username || '').toLowerCase(),
        ownerRole: (asset.owner_role || '').toLowerCase(),
        icon:
          asset.category?.toLowerCase() === 'electronics'
            ? '💻'
            : asset.category?.toLowerCase() === 'appliances'
              ? '🧊'
              : asset.category?.toLowerCase() === 'furniture'
                ? '🛋️'
                : asset.category?.toLowerCase() === 'vehicles'
                  ? '🚗'
                  : '📦',
        warranty: asset.warranty_expiry
          ? new Date(asset.warranty_expiry + 'T00:00:00').toLocaleDateString('en-IN', {
            day: '2-digit',
            month: 'short',
            year: 'numeric',
          })
          : 'Not added',
      }));

      setAssets(formattedAssets);
    } catch (error) {
      logSafeApiError('Error fetching assets', error);
      setAssetsError('Could not load family assets.');
    } finally {
      setAssetsLoading(false);
    }
  }, [isLoggedIn]);

  // Helper to fetch family members
  const fetchFamilyMembers = useCallback(async () => {
    if (!isLoggedIn) return;
    setFamilyLoading(true);
    setFamilyError('');
    try {
      const response = await api.get('families/members/');
      setFamilyMembers(response.data);
    } catch (error) {
      logSafeApiError('Error fetching family members', error);
      setFamilyError('Could not load family members.');
    } finally {
      setFamilyLoading(false);
    }
  }, [isLoggedIn]);

  // Helper to fetch maintenance tasks
  const fetchMaintenance = useCallback(async () => {
    if (!isLoggedIn) return;
    setMaintenanceLoading(true);
    setMaintenanceError('');
    try {
      const response = await api.get('families/maintenance/');
      const maintenanceList = Array.isArray(response.data)
        ? response.data
        : response.data.results || [];

      const formattedTasks = maintenanceList.map((item) => {
        const itemAssetId = typeof item.asset === 'object' ? item.asset?.id : item.asset;
        const rawAssetName = typeof item.asset === 'object' ? item.asset?.name || '' : '';
        return {
          id: item.id,
          rawStatus: item.status || 'pending',
          assetId: itemAssetId,
          rawAssetName,
          title: item.title,
          description: item.description || '',
          dueDateRaw: item.due_date || '',
          cost: item.cost != null ? item.cost : '',
          asset: rawAssetName || 'Home asset',
          due: item.due_date
            ? new Date(item.due_date + 'T00:00:00').toLocaleDateString('en-IN', {
              day: '2-digit',
              month: 'short',
              year: 'numeric',
            })
            : 'Not scheduled',
          status: item.status === 'in_progress'
            ? 'In Progress'
            : item.status
              ? item.status.charAt(0).toUpperCase() + item.status.slice(1)
              : 'Pending',
        };
      });

      setTasks(formattedTasks);
    } catch (error) {
      logSafeApiError('Error fetching maintenance', error);
      setMaintenanceError('Could not load maintenance records.');
    } finally {
      setMaintenanceLoading(false);
    }
  }, [isLoggedIn]);

  // Helper to fetch expenses
  const fetchExpenses = useCallback(async () => {
    if (!isLoggedIn) return;
    setExpensesLoading(true);
    setExpensesError('');
    try {
      const response = await api.get('families/expenses/');
      setExpenses(Array.isArray(response.data) ? response.data : response.data.results || []);
    } catch (error) {
      logSafeApiError('Error fetching expenses', error);
      setExpensesError('Could not load expenses. Please try again.');
    } finally {
      setExpensesLoading(false);
    }
  }, [isLoggedIn]);

  // Helper to fetch notifications
  const fetchNotifications = useCallback(async () => {
    if (!isLoggedIn) return;
    setNotificationsLoading(true);
    setNotificationsError('');
    try {
      const response = await api.get('families/notifications/');
      const notificationList = Array.isArray(response.data)
        ? response.data
        : response.data.results || [];
      setNotifications(notificationList);
    } catch (error) {
      logSafeApiError('Error fetching notifications', error);
      setNotificationsError('Could not load notifications.');
    } finally {
      setNotificationsLoading(false);
    }
  }, [isLoggedIn]);

  // Helper to fetch join requests (Admin only)
  const fetchJoinRequests = useCallback(async () => {
    if (!currentUser?.is_family_admin) return;
    setJoinRequestsLoading(true);
    try {
      const response = await api.get('families/join-requests/pending/');
      setJoinRequests(Array.isArray(response.data) ? response.data : response.data.results || []);
    } catch (error) {
      logSafeApiError('Error fetching join requests', error);
    } finally {
      setJoinRequestsLoading(false);
    }
  }, [currentUser?.is_family_admin]);

  // Trigger loads on login and page changes
  useEffect(() => {
    if (!isLoggedIn || currentPath === '/') return undefined;
    let cancelled = false;
    Promise.resolve().then(() => {
      if (cancelled) return;
      fetchFamilyMembers();
      fetchAssets();
      fetchExpenses();
      fetchNotifications();
    });
    return () => {
      cancelled = true;
    };
  }, [isLoggedIn, currentPath, fetchFamilyMembers, fetchAssets, fetchExpenses, fetchNotifications]);

  useEffect(() => {
    if (!isLoggedIn || currentPath === '/') return undefined;
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) {
        fetchMaintenance();
      }
    });
    return () => {
      cancelled = true;
    };
  }, [isLoggedIn, currentPath, fetchMaintenance]);

  useEffect(() => {
    if (!currentUser?.is_family_admin || currentPath === '/') return undefined;
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) {
        fetchJoinRequests();
      }
    });
    return () => {
      cancelled = true;
    };
  }, [currentUser, currentPath, fetchJoinRequests]);

  // Filtered Assets based on search & member filter
  const filteredAssets = useMemo(() => {
    return assets.filter((asset) => {
      const matchesSearch = `${asset.name} ${asset.owner} ${asset.category} ${asset.brand} ${asset.notes}`
        .toLowerCase()
        .includes(search.toLowerCase());

      const selected = selectedMember?.toLowerCase().trim();
      let matchesOwner = true;

      if (!selected || selected === 'all') {
        matchesOwner = true;
      } else if (selected === 'shared') {
        matchesOwner = asset.ownershipType === 'shared';
      } else {
        matchesOwner =
          asset.ownerUsername?.toLowerCase() === selected ||
          asset.owner?.toLowerCase() === selected ||
          String(asset.ownerId) === selected;
      }

      return matchesSearch && matchesOwner;
    });
  }, [assets, search, selectedMember]);

  // Dashboard Metrics & Calculations
  const todayLocalIso = useMemo(() => {
    const year = todayStart.getFullYear();
    const month = String(todayStart.getMonth() + 1).padStart(2, '0');
    const day = String(todayStart.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  }, [todayStart]);

  const unreadNotificationsCount = notifications.filter((n) => !n.is_read).length;
  const totalExpenses = expenses.reduce((sum, exp) => sum + Number(exp.amount || 0), 0);
  const openTasks = tasks.filter((t) => {
    const status = t.rawStatus || t.status?.toLowerCase();
    return status === 'pending' || status === 'in_progress' || status === 'in progress';
  }).length;
  const completedTasks = tasks.filter((t) => t.status === 'Completed').length;
  const taskResolutionRate = tasks.length > 0 ? Math.round((completedTasks / tasks.length) * 100) : 0;

  const expenseSummary = useMemo(() => {
    const currentYear = todayStart.getFullYear();
    const currentMonth = todayStart.getMonth();
    let totalAmount = 0;
    let monthAmount = 0;
    let monthCount = 0;
    const categoryAmounts = {
      utilities: 0,
      groceries: 0,
      maintenance: 0,
      repairs: 0,
      furniture: 0,
      other: 0,
    };
    const categoryCounts = {
      all: expenses.length,
      utilities: 0,
      groceries: 0,
      maintenance: 0,
      repairs: 0,
      furniture: 0,
      other: 0,
    };

    expenses.forEach((exp) => {
      const amount = Number(exp.amount || 0);
      totalAmount += amount;

      const rawCat = (exp.category || 'other').toLowerCase();
      const catKey = EXPENSE_CATEGORY_META[rawCat] ? rawCat : 'other';
      categoryCounts[catKey] += 1;
      categoryAmounts[catKey] += amount;

      if (exp.expense_date) {
        const expDate = new Date(`${exp.expense_date}T00:00:00`);
        if (
          !Number.isNaN(expDate.getTime()) &&
          expDate.getFullYear() === currentYear &&
          expDate.getMonth() === currentMonth
        ) {
          monthAmount += amount;
          monthCount += 1;
        }
      }
    });

    let topCategoryKey = null;
    let topCategoryAmount = 0;
    Object.entries(categoryAmounts).forEach(([key, amt]) => {
      if (amt > topCategoryAmount) {
        topCategoryKey = key;
        topCategoryAmount = amt;
      }
    });

    return {
      totalAmount,
      totalCount: expenses.length,
      monthAmount,
      monthCount,
      monthLabel: todayStart.toLocaleDateString('en-IN', {
        month: 'short',
        year: 'numeric',
      }),
      categoryCounts,
      topCategoryKey,
      topCategoryAmount,
      averageAmount: expenses.length > 0 ? totalAmount / expenses.length : 0,
    };
  }, [expenses, todayStart]);

  const expensePayerOptions = useMemo(() => {
    const seen = new Set();
    const options = [];

    familyMembers.forEach((member) => {
      const key = String(member.id);
      if (seen.has(key)) return;
      seen.add(key);
      const fullName = `${member.first_name || ''} ${member.last_name || ''}`.trim();
      const label = fullName || member.username;
      options.push({
        value: key,
        label: member.id === currentUser?.id ? `${label} (You)` : label,
      });
    });

    let hasUnknown = false;
    expenses.forEach((exp) => {
      if (exp.paid_by == null) {
        hasUnknown = true;
        return;
      }
      const key = String(exp.paid_by);
      if (!seen.has(key)) {
        seen.add(key);
        options.push({
          value: key,
          label: exp.paid_by_name || 'Former Member',
        });
      }
    });

    if (hasUnknown) {
      options.push({ value: 'unknown', label: 'Unknown' });
    }

    return options;
  }, [familyMembers, expenses, currentUser?.id]);

  const isExpenseFilterActive = Boolean(
    expenseSearch.trim() || expenseCategoryFilter !== 'all' || expensePayerFilter !== 'all'
  );

  const hasAnyExpenseControlsActive = Boolean(
    isExpenseFilterActive || expenseSort !== 'newest'
  );

  const filteredExpenses = useMemo(() => {
    const query = expenseSearch.trim().toLowerCase();

    const list = expenses.filter((exp) => {
      const rawCat = (exp.category || 'other').toLowerCase();
      const catKey = EXPENSE_CATEGORY_META[rawCat] ? rawCat : 'other';

      if (expenseCategoryFilter !== 'all' && catKey !== expenseCategoryFilter) {
        return false;
      }

      if (expensePayerFilter !== 'all') {
        if (expensePayerFilter === 'unknown') {
          if (exp.paid_by != null) return false;
        } else if (String(exp.paid_by) !== expensePayerFilter) {
          return false;
        }
      }

      if (query) {
        const catLabel = (EXPENSE_CATEGORY_META[catKey]?.label || rawCat).toLowerCase();
        const matchesQuery =
          (exp.title || '').toLowerCase().includes(query) ||
          (exp.description || '').toLowerCase().includes(query) ||
          (exp.paid_by_name || '').toLowerCase().includes(query) ||
          catLabel.includes(query);
        if (!matchesQuery) return false;
      }

      return true;
    });

    const sorted = [...list];
    sorted.sort((a, b) => {
      if (expenseSort === 'oldest') {
        const dateCmp = (a.expense_date || '').localeCompare(b.expense_date || '');
        if (dateCmp !== 0) return dateCmp;
        return (a.id || 0) - (b.id || 0);
      }
      if (expenseSort === 'highest') {
        const amtCmp = Number(b.amount || 0) - Number(a.amount || 0);
        if (amtCmp !== 0) return amtCmp;
        const dateCmp = (b.expense_date || '').localeCompare(a.expense_date || '');
        if (dateCmp !== 0) return dateCmp;
        return (b.id || 0) - (a.id || 0);
      }
      if (expenseSort === 'lowest') {
        const amtCmp = Number(a.amount || 0) - Number(b.amount || 0);
        if (amtCmp !== 0) return amtCmp;
        const dateCmp = (b.expense_date || '').localeCompare(a.expense_date || '');
        if (dateCmp !== 0) return dateCmp;
        return (b.id || 0) - (a.id || 0);
      }
      const dateCmp = (b.expense_date || '').localeCompare(a.expense_date || '');
      if (dateCmp !== 0) return dateCmp;
      return (b.id || 0) - (a.id || 0);
    });

    return sorted;
  }, [expenses, expenseSearch, expenseCategoryFilter, expensePayerFilter, expenseSort]);

  const filteredExpensesTotal = useMemo(
    () => filteredExpenses.reduce((sum, exp) => sum + Number(exp.amount || 0), 0),
    [filteredExpenses]
  );


  // Warranty Status Calculations
  const warrantyStats = useMemo(() => {
    const next30Days = new Date(todayStart);
    next30Days.setDate(todayStart.getDate() + 30);

    const expired = assets.filter((asset) => {
      if (!asset.warrantyExpiry) return false;
      const expiry = new Date(asset.warrantyExpiry + 'T00:00:00');
      return expiry < todayStart;
    });

    const expiringSoon = assets.filter((asset) => {
      if (!asset.warrantyExpiry) return false;
      const expiry = new Date(asset.warrantyExpiry + 'T00:00:00');
      return expiry >= todayStart && expiry <= next30Days;
    });

    const active = assets.filter((asset) => {
      if (!asset.warrantyExpiry) return false;
      const expiry = new Date(asset.warrantyExpiry + 'T00:00:00');
      return expiry > next30Days;
    });

    return {
      expired,
      expiringSoon,
      active,
      expiredCount: expired.length,
      expiringSoonCount: expiringSoon.length,
      activeCount: active.length,
    };
  }, [assets, todayStart]);

  const activeWarrantiesCount = warrantyStats.activeCount;

  const warrantyPageData = useMemo(() => {
    const counts = {
      all: assets.length,
      active: 0,
      expiring_soon: 0,
      expired: 0,
      no_date: 0,
    };

    const rows = assets.map((asset) => {
      const expiry = asset.warrantyExpiry ? new Date(asset.warrantyExpiry + 'T00:00:00') : null;
      const diffDays = expiry ? Math.ceil((expiry - todayStart) / (1000 * 60 * 60 * 24)) : null;

      let statusKey = 'active';
      let statusText = 'Active';
      let statusClass = 'hm-badge-green';

      if (!expiry) {
        statusKey = 'no_date';
        statusText = 'No Date Added';
        statusClass = 'hm-badge-neutral';
      } else if (diffDays < 0) {
        statusKey = 'expired';
        statusText = 'Expired';
        statusClass = 'hm-badge-red';
      } else if (diffDays <= 30) {
        statusKey = 'expiring_soon';
        statusText = 'Expiring Soon';
        statusClass = 'hm-badge-amber';
      }

      counts[statusKey] += 1;

      return {
        asset,
        diffDays,
        statusKey,
        statusText,
        statusClass,
      };
    });

    const query = warrantySearch.trim().toLowerCase();
    const filteredRows = rows.filter(({ asset, statusKey }) => {
      if (warrantyStatusFilter !== 'all' && statusKey !== warrantyStatusFilter) {
        return false;
      }
      if (query) {
        const nameMatch = (asset.name || '').toLowerCase().includes(query);
        const brandMatch = (asset.brand || '').toLowerCase().includes(query);
        if (!nameMatch && !brandMatch) {
          return false;
        }
      }
      return true;
    });

    return {
      counts,
      filteredRows,
      hasActiveFilters: Boolean(query || warrantyStatusFilter !== 'all'),
    };
  }, [assets, todayStart, warrantySearch, warrantyStatusFilter]);

  const updateWarrantyFilter = useCallback((nextStatus) => {
    const validatedStatus = VALID_WARRANTY_FILTERS.has(nextStatus) ? nextStatus : 'all';
    setWarrantyStatusFilter(validatedStatus);
    warrantyStatusFilterRef.current = validatedStatus;
    if (currentPathRef.current === '/dashboard' && pageRef.current === 'Warranties') {
      window.history.replaceState(
        { hmPage: 'Warranties', hmWarrantyStatus: validatedStatus },
        '',
        '/dashboard'
      );
    }
  }, []);

  const resetWarrantyFilters = () => {
    setWarrantySearch('');
    updateWarrantyFilter('all');
  };


  // Asset Categories Count
  const categoryCounts = useMemo(() => {
    const counts = { electronics: 0, appliances: 0, furniture: 0, vehicles: 0, other: 0 };
    assets.forEach((asset) => {
      const cat = asset.category?.toLowerCase();
      if (counts[cat] !== undefined) {
        counts[cat]++;
      } else {
        counts.other++;
      }
    });
    return counts;
  }, [assets]);

  const maxCategoryCount = Math.max(
    categoryCounts.electronics,
    categoryCounts.appliances,
    categoryCounts.furniture,
    categoryCounts.vehicles,
    categoryCounts.other,
    1
  );

  // Assets the current user can manage maintenance tasks for (shared + own personal)
  const manageableMaintenanceAssets = useMemo(
    () =>
      assets.filter(
        (asset) => asset.ownershipType === 'shared' || asset.ownerId === currentUser?.id
      ),
    [assets, currentUser?.id]
  );

  const getMaintenanceTaskPermissions = useCallback(
    (task) => {
      const targetAsset = assets.find((a) => a.id === task.assetId);
      if (!targetAsset) {
        return { canManage: false, canDelete: false, isPersonalOther: false };
      }
      const isShared = targetAsset.ownershipType === 'shared';
      const isOwner = targetAsset.ownerId === currentUser?.id;
      return {
        canManage: isShared || isOwner,
        canDelete: isShared ? Boolean(currentUser?.is_family_admin) : isOwner,
        isPersonalOther: !isShared && !isOwner,
      };
    },
    [assets, currentUser?.id, currentUser?.is_family_admin]
  );

  const isTaskOverdue = useCallback(
    (task) => {
      if (task.rawStatus === 'completed' || !task.dueDateRaw) return false;
      const due = new Date(task.dueDateRaw + 'T00:00:00');
      return !Number.isNaN(due.getTime()) && due < todayStart;
    },
    [todayStart]
  );

  const maintSummary = useMemo(() => {
    let pending = 0;
    let inProgress = 0;
    let completed = 0;
    let overdue = 0;

    tasks.forEach((task) => {
      if (task.rawStatus === 'completed') {
        completed += 1;
      } else {
        if (task.rawStatus === 'in_progress') {
          inProgress += 1;
        } else {
          pending += 1;
        }
        if (isTaskOverdue(task)) {
          overdue += 1;
        }
      }
    });

    return {
      total: tasks.length,
      pending,
      inProgress,
      completed,
      overdue,
    };
  }, [tasks, isTaskOverdue]);

  const groupedMaintenance = useMemo(() => {
    const assetById = new Map(assets.map((asset) => [asset.id, asset]));
    const query = maintSearch.trim().toLowerCase();
    const groupsMap = new Map();

    tasks.forEach((task) => {
      const assetObj = assetById.get(task.assetId);
      const assetName = assetObj?.name || task.rawAssetName || 'Home asset';
      const taskOverdue = isTaskOverdue(task);

      const matchesStatus =
        maintStatusFilter === 'all'
          ? true
          : maintStatusFilter === 'overdue'
            ? taskOverdue
            : task.rawStatus === maintStatusFilter;

      if (!matchesStatus) return;

      if (query) {
        const matchesQuery =
          assetName.toLowerCase().includes(query) ||
          (task.title || '').toLowerCase().includes(query);
        if (!matchesQuery) return;
      }

      const groupKey = task.assetId != null ? String(task.assetId) : 'unassigned';
      if (!groupsMap.has(groupKey)) {
        const canAddTask = Boolean(
          assetObj &&
          (assetObj.ownershipType === 'shared' || assetObj.ownerId === currentUser?.id)
        );
        groupsMap.set(groupKey, {
          key: groupKey,
          assetId: task.assetId,
          assetName,
          assetObj,
          canAddTask,
          tasks: [],
          activeCount: 0,
          completedCount: 0,
          overdueCount: 0,
        });
      }

      const group = groupsMap.get(groupKey);
      const enrichedTask = { ...task, asset: assetName, isOverdue: taskOverdue };
      group.tasks.push(enrichedTask);
      if (task.rawStatus === 'completed') {
        group.completedCount += 1;
      } else {
        group.activeCount += 1;
        if (taskOverdue) group.overdueCount += 1;
      }
    });

    const groups = Array.from(groupsMap.values());
    groups.forEach((group) => {
      group.tasks.sort((a, b) => {
        const aDone = a.rawStatus === 'completed';
        const bDone = b.rawStatus === 'completed';
        if (aDone !== bDone) return aDone ? 1 : -1;

        if (!aDone) {
          if (a.dueDateRaw && b.dueDateRaw) {
            const cmp = a.dueDateRaw.localeCompare(b.dueDateRaw);
            if (cmp !== 0) return cmp;
          } else if (a.dueDateRaw || b.dueDateRaw) {
            return a.dueDateRaw ? -1 : 1;
          }
          return a.id - b.id;
        }

        if (a.dueDateRaw && b.dueDateRaw) {
          const cmp = b.dueDateRaw.localeCompare(a.dueDateRaw);
          if (cmp !== 0) return cmp;
        }
        return b.id - a.id;
      });
    });

    groups.sort((a, b) => {
      if ((a.activeCount > 0) !== (b.activeCount > 0)) {
        return a.activeCount > 0 ? -1 : 1;
      }
      const nameCmp = a.assetName.localeCompare(b.assetName);
      if (nameCmp !== 0) return nameCmp;
      return (a.assetId || 0) - (b.assetId || 0);
    });

    return groups;
  }, [assets, tasks, maintSearch, maintStatusFilter, currentUser?.id, isTaskOverdue]);

  const toggleAssetGroup = useCallback((groupKey) => {
    setCollapsedAssetGroups((prev) => ({
      ...prev,
      [groupKey]: !prev[groupKey],
    }));
  }, []);

  // Automated Rule-Based AI Home Insights
  const homeInsights = useMemo(() => {
    const insights = [];

    // 1. Overdue maintenance checks
    const overdueTasks = tasks.filter((t) => {
      if (t.status === 'Completed' || !t.dueDateRaw) return false;
      const d = new Date(t.dueDateRaw + 'T00:00:00');
      return d < todayStart;
    });
    if (overdueTasks.length > 0) {
      insights.push({
        type: 'danger',
        icon: '⚠️',
        title: `${overdueTasks.length} Overdue Maintenance Task${overdueTasks.length > 1 ? 's' : ''}`,
        text: `Action required: "${overdueTasks[0].title}" is past due (${overdueTasks[0].due}).`,
      });
    }

    // 2. Upcoming maintenance (due within next 7 days)
    const upcomingTasks = tasks.filter((t) => {
      if (t.status === 'Completed' || !t.dueDateRaw) return false;
      const d = new Date(t.dueDateRaw + 'T00:00:00');
      const diffDays = Math.ceil((d - todayStart) / (1000 * 60 * 60 * 24));
      return diffDays >= 0 && diffDays <= 7;
    });
    if (upcomingTasks.length > 0) {
      insights.push({
        type: 'warning',
        icon: '🔧',
        title: `${upcomingTasks.length} Upcoming Maintenance Task${upcomingTasks.length > 1 ? 's' : ''}`,
        text: `"${upcomingTasks[0].title}" scheduled for ${upcomingTasks[0].due}.`,
      });
    }

    // 3. Warranties expiring within 30 days
    const expiringSoon = assets.filter((a) => {
      if (!a.warrantyExpiry) return false;
      const exp = new Date(a.warrantyExpiry + 'T00:00:00');
      const diffDays = Math.ceil((exp - todayStart) / (1000 * 60 * 60 * 24));
      return diffDays >= 0 && diffDays <= 30;
    });
    if (expiringSoon.length > 0) {
      insights.push({
        type: 'warning',
        icon: '🛡️',
        title: `${expiringSoon.length} Warranty Expiring Soon`,
        text: `Warranty for ${expiringSoon[0].name} expires on ${expiringSoon[0].warranty}. Consider inspection or claim.`,
      });
    }

    // 4. Financial / Expense tracker insight
    if (totalExpenses > 0) {
      insights.push({
        type: 'info',
        icon: '💡',
        title: 'Household Expenditure Summary',
        text: `₹${totalExpenses.toLocaleString('en-IN')} tracked across ${expenses.length} expense record${expenses.length > 1 ? 's' : ''}.`,
      });
    }

    // 5. Default healthy insight if nothing urgent
    if (insights.length === 0) {
      insights.push({
        type: 'success',
        icon: '✨',
        title: 'All Systems Operational',
        text: 'All preventive maintenance is up to date and no household warranties are expiring this month.',
      });
    }

    return insights;
  }, [tasks, assets, totalExpenses, expenses.length, todayStart]);

  // Asset Actions
  async function addSampleAsset(event) {
    event.preventDefault();
    if (!newAsset.trim()) {
      showToast({
        type: 'warning',
        title: 'Missing Asset Name',
        message: 'Please enter a name for this asset.',
      });
      return;
    }

    const isAdmin = Boolean(currentUser?.is_family_admin);
    const assetData = {
      name: newAsset.trim(),
      category: newAssetCategory,
      brand: newAssetBrand.trim(),
      purchase_date: newAssetPurchaseDate || null,
      purchase_price: newAssetPurchasePrice ? Number(newAssetPurchasePrice) : null,
      warranty_expiry: newAssetWarrantyExpiry || null,
      notes: newAssetNotes.trim(),
      ownership_type: newAssetOwnershipType,
      owner:
        newAssetOwnershipType === 'personal'
          ? isAdmin && newAssetOwner
            ? Number(newAssetOwner)
            : currentUser?.id
          : null,
      purchased_by: newAssetPurchasedBy ? Number(newAssetPurchasedBy) : (currentUser?.id || null),
    };

    try {
      await api.post('families/assets/', assetData);
      closeAddAssetModal();
      await fetchAssets();
      showToast({
        type: 'success',
        title: 'Asset Added',
        message: `"${assetData.name}" has been added to your family catalog.`,
      });
    } catch (error) {
      logSafeApiError('Error adding asset', error);
      showToast({
        type: 'error',
        title: 'Could Not Add Asset',
        message: formatApiError(error, 'Failed to add asset.'),
      });
    }
  }

  const startEditingAsset = (asset) => {
    setEditingAsset(asset);
    setEditAssetForm({
      name: asset.name || '',
      category: asset.category || 'electronics',
      brand: asset.brand || '',
      ownership_type: asset.ownershipType || 'personal',
      owner: asset.ownerId ? String(asset.ownerId) : '',
      purchased_by: asset.purchasedById ? String(asset.purchasedById) : '',
      purchase_date: asset.purchaseDate || '',
      purchase_price: asset.price !== null && asset.price !== undefined ? String(asset.price) : '',
      warranty_expiry: asset.warrantyExpiry || '',
      notes: asset.notes || '',
    });
  };

  const handleUpdateAsset = async (e) => {
    e.preventDefault();
    if (!editingAsset) return;

    try {
      const canConvertAsset = Boolean(
        currentUser?.is_family_admin &&
        (editingAsset.ownershipType === 'shared' || editingAsset.ownerId === currentUser?.id)
      );
      const nextOwnershipType = canConvertAsset
        ? editAssetForm.ownership_type
        : editingAsset.ownershipType;
      const nextOwner =
        nextOwnershipType === 'shared'
          ? null
          : editingAsset.ownershipType === 'personal'
            ? editingAsset.ownerId
            : editAssetForm.owner
              ? Number(editAssetForm.owner)
              : null;

      const payload = {
        name: editAssetForm.name.trim(),
        category: editAssetForm.category,
        brand: editAssetForm.brand.trim(),
        ownership_type: nextOwnershipType,
        owner: nextOwner,
        purchased_by: editAssetForm.purchased_by ? Number(editAssetForm.purchased_by) : null,
        purchase_date: editAssetForm.purchase_date || null,
        purchase_price: editAssetForm.purchase_price ? Number(editAssetForm.purchase_price) : null,
        warranty_expiry: editAssetForm.warranty_expiry || null,
        notes: editAssetForm.notes.trim(),
      };

      await api.patch(`families/assets/${editingAsset.id}/`, payload);
      setEditingAsset(null);
      await fetchAssets();
      showToast({
        type: 'success',
        title: 'Asset Updated',
        message: `"${payload.name}" was updated successfully.`,
      });
    } catch (error) {
      logSafeApiError('Error updating asset', error);
      showToast({
        type: 'error',
        title: 'Update Failed',
        message: formatApiError(error, 'Failed to update asset.'),
      });
    }
  };

  const deleteAsset = (assetId) => {
    const targetAsset = assets.find((a) => a.id === assetId);
    openConfirm({
      tone: 'danger',
      title: 'Delete Asset?',
      message: `Are you sure you want to remove "${targetAsset?.name || 'this asset'}"? Associated maintenance tasks will also be removed.`,
      confirmText: 'Delete Asset',
      onConfirm: async () => {
        try {
          await api.delete(`families/assets/${assetId}/`);
          setAssets((prev) => prev.filter((a) => a.id !== assetId));
          setTasks((prev) => prev.filter((t) => t.assetId !== assetId));
          showToast({
            type: 'success',
            title: 'Asset Deleted',
            message: `"${targetAsset?.name || 'Asset'}" has been removed.`,
          });
        } catch (error) {
          logSafeApiError('Error deleting asset', error);
          showToast({
            type: 'error',
            title: 'Delete Rejected',
            message: formatApiError(error, 'Failed to delete asset. Check your permissions.'),
          });
        }
      },
    });
  };

  const NEGATIVE_MAINTENANCE_COST_MESSAGE =
    'Estimated maintenance cost cannot be negative. Enter ₹0 or a positive amount, or leave it blank.';

  const getMaintenanceErrorMessage = (error, fallbackMessage) => {
    const costErrors = error?.response?.data?.cost;
    if (Array.isArray(costErrors) || typeof costErrors === 'string') {
      const joined = (Array.isArray(costErrors) ? costErrors.join(' ') : costErrors).toLowerCase();
      if (joined.includes('greater than or equal to 0') || joined.includes('negative')) {
        return NEGATIVE_MAINTENANCE_COST_MESSAGE;
      }
    }
    return formatApiError(error, fallbackMessage);
  };

  const parseValidatedMaintenanceCost = (rawValue) => {
    const trimmed = String(rawValue ?? '').trim();
    if (trimmed === '') return { valid: true, cost: null };
    const parsed = Number(trimmed);
    if (!Number.isFinite(parsed) || parsed < 0) {
      return { valid: false, cost: null };
    }
    return { valid: true, cost: parsed };
  };

  // Maintenance Actions
  const handleCreateMaintenance = async (event) => {
    event.preventDefault();
    setMaintenanceFormError('');

    if (!maintenanceForm.asset || !maintenanceForm.title.trim() || !maintenanceForm.due_date) {
      const message = 'Please fill in Asset, Task Title, and Due Date.';
      setMaintenanceFormError(message);
      showToast({
        type: 'warning',
        title: 'Required Fields Missing',
        message,
      });
      return;
    }

    const { valid: isCostValid, cost: parsedCost } = parseValidatedMaintenanceCost(maintenanceForm.cost);
    if (!isCostValid) {
      setMaintenanceFormError(NEGATIVE_MAINTENANCE_COST_MESSAGE);
      showToast({
        type: 'warning',
        title: 'Invalid Estimated Cost',
        message: NEGATIVE_MAINTENANCE_COST_MESSAGE,
      });
      return;
    }

    setMaintenanceSaving(true);
    try {
      const payload = {
        asset: Number(maintenanceForm.asset),
        title: maintenanceForm.title.trim(),
        description: maintenanceForm.description.trim(),
        due_date: maintenanceForm.due_date,
        cost: parsedCost,
        status: 'pending',
      };

      await api.post('families/maintenance/', payload);
      closeAddMaintenanceModal();
      await fetchMaintenance();
      showToast({
        type: 'success',
        title: 'Task Scheduled',
        message: `"${payload.title}" has been added to maintenance.`,
      });
    } catch (error) {
      logSafeApiError('Error creating maintenance', error);
      const message = getMaintenanceErrorMessage(error, 'Could not create maintenance task.');
      setMaintenanceFormError(message);
      showToast({
        type: 'error',
        title: 'Could Not Create Task',
        message,
      });
    } finally {
      setMaintenanceSaving(false);
    }
  };

  const startEditingMaintenance = (task) => {
    setMaintenanceFormError('');
    setEditingMaintenance(task);
    setEditMaintenanceForm({
      asset: task.assetId ? String(task.assetId) : '',
      title: task.title || '',
      description: task.description || '',
      due_date: task.dueDateRaw || '',
      cost: task.cost !== '' && task.cost != null ? String(task.cost) : '',
      status: task.rawStatus || 'pending',
    });
  };

  const handleUpdateMaintenance = async (event) => {
    event.preventDefault();
    if (!editingMaintenance) return;
    setMaintenanceFormError('');

    if (!editMaintenanceForm.asset || !editMaintenanceForm.title.trim() || !editMaintenanceForm.due_date) {
      const message = 'Please fill in Asset, Title, and Due Date.';
      setMaintenanceFormError(message);
      showToast({
        type: 'warning',
        title: 'Required Fields Missing',
        message,
      });
      return;
    }

    const { valid: isCostValid, cost: parsedCost } = parseValidatedMaintenanceCost(editMaintenanceForm.cost);
    if (!isCostValid) {
      setMaintenanceFormError(NEGATIVE_MAINTENANCE_COST_MESSAGE);
      showToast({
        type: 'warning',
        title: 'Invalid Estimated Cost',
        message: NEGATIVE_MAINTENANCE_COST_MESSAGE,
      });
      return;
    }

    setMaintenanceSaving(true);
    try {
      const payload = {
        asset: Number(editMaintenanceForm.asset),
        title: editMaintenanceForm.title.trim(),
        description: editMaintenanceForm.description.trim(),
        due_date: editMaintenanceForm.due_date,
        cost: parsedCost,
        status: editMaintenanceForm.status || 'pending',
      };

      await api.patch(`families/maintenance/${editingMaintenance.id}/`, payload);
      closeEditMaintenanceModal();
      await fetchMaintenance();
      showToast({
        type: 'success',
        title: 'Task Updated',
        message: `"${payload.title}" has been updated.`,
      });
    } catch (error) {
      logSafeApiError('Error updating maintenance', error);
      const message = getMaintenanceErrorMessage(error, 'Failed to update maintenance task.');
      setMaintenanceFormError(message);
      showToast({
        type: 'error',
        title: 'Update Failed',
        message,
      });
    } finally {
      setMaintenanceSaving(false);
    }
  };

  const handleUpdateMaintenanceStatus = async (task) => {
    const newStatus = task.rawStatus === 'completed' ? 'pending' : 'completed';
    try {
      await api.patch(`families/maintenance/${task.id}/`, { status: newStatus });
      setTasks((prev) =>
        prev.map((t) =>
          t.id === task.id
            ? {
              ...t,
              rawStatus: newStatus,
              status: newStatus.charAt(0).toUpperCase() + newStatus.slice(1),
            }
            : t
        )
      );
      showToast({
        type: 'success',
        title: newStatus === 'completed' ? 'Task Completed' : 'Task Reopened',
        message: `"${task.title}" marked as ${newStatus}.`,
      });
    } catch (error) {
      logSafeApiError('Error updating task status', error);
      showToast({
        type: 'error',
        title: 'Status Update Failed',
        message: formatApiError(error, 'Failed to update maintenance status.'),
      });
    }
  };

  const handleDeleteMaintenance = (taskId) => {
    const targetTask = tasks.find((t) => t.id === taskId);
    openConfirm({
      tone: 'danger',
      title: 'Delete Maintenance Task?',
      message: `Are you sure you want to delete "${targetTask?.title || 'this maintenance task'}"?`,
      confirmText: 'Delete Task',
      onConfirm: async () => {
        try {
          await api.delete(`families/maintenance/${taskId}/`);
          setTasks((prev) => prev.filter((t) => t.id !== taskId));
          showToast({
            type: 'success',
            title: 'Task Deleted',
            message: `"${targetTask?.title || 'Maintenance task'}" has been removed.`,
          });
        } catch (error) {
          logSafeApiError('Error deleting task', error);
          showToast({
            type: 'error',
            title: 'Delete Rejected',
            message: formatApiError(error, 'Failed to delete maintenance task.'),
          });
        }
      },
    });
  };

  // Expense Actions
  const handleAddExpense = async (e) => {
    e.preventDefault();

    if (
      !newExpense.title.trim() ||
      !newExpense.amount ||
      Number(newExpense.amount) <= 0 ||
      !newExpense.expense_date
    ) {
      showToast({
        type: 'warning',
        title: 'Invalid Expense Details',
        message: 'Please fill in a valid Expense Title, positive Amount, and Date.',
      });
      return;
    }

    if (newExpense.expense_date > todayLocalIso) {
      showToast({
        type: 'warning',
        title: 'Invalid Expense Date',
        message: 'Expense date cannot be in the future.',
      });
      return;
    }

    setExpenseSaving(true);
    try {
      const title = newExpense.title.trim();
      await api.post('families/expenses/', {
        title,
        category: newExpense.category,
        amount: Number(newExpense.amount),
        expense_date: newExpense.expense_date,
        description: newExpense.description.trim(),
        paid_by: newExpense.paid_by ? Number(newExpense.paid_by) : undefined,
      });

      closeAddExpenseModal();
      await fetchExpenses();
      showToast({
        type: 'success',
        title: 'Expense Logged',
        message: `"${title}" has been recorded in your ledger.`,
      });
    } catch (error) {
      logSafeApiError('Error adding expense', error);
      showToast({
        type: 'error',
        title: 'Could Not Log Expense',
        message: formatApiError(error, 'Failed to add expense.'),
      });
    } finally {
      setExpenseSaving(false);
    }
  };

  const handleDeleteExpense = (expenseId) => {
    const targetExpense = expenses.find((exp) => exp.id === expenseId);
    openConfirm({
      tone: 'danger',
      title: 'Delete Expense?',
      message: `Are you sure you want to delete "${targetExpense?.title || 'this expense record'}"?`,
      confirmText: 'Delete Expense',
      onConfirm: async () => {
        try {
          await api.delete(`families/expenses/${expenseId}/`);
          setExpenses((prev) => prev.filter((exp) => exp.id !== expenseId));
          showToast({
            type: 'success',
            title: 'Expense Deleted',
            message: `"${targetExpense?.title || 'Expense'}" was removed from the ledger.`,
          });
        } catch (error) {
          logSafeApiError('Error deleting expense', error);
          showToast({
            type: 'error',
            title: 'Delete Rejected',
            message: formatApiError(error, 'Failed to delete expense.'),
          });
        }
      },
    });
  };

  const handleEditExpense = (expense) => {
    setEditingExpense(expense);

    setEditExpenseForm({
      title: expense.title || '',
      category: expense.category || 'utilities',
      amount: expense.amount || '',
      expense_date: expense.expense_date || '',
      description: expense.description || '',
      paid_by: expense.paid_by ? String(expense.paid_by) : '',
    });
  };

  const handleUpdateExpense = async (e) => {
    e.preventDefault();
    if (!editingExpense) return;

    if (
      !editExpenseForm.title.trim() ||
      !editExpenseForm.amount ||
      Number(editExpenseForm.amount) <= 0 ||
      !editExpenseForm.expense_date
    ) {
      showToast({
        type: 'warning',
        title: 'Invalid Expense Details',
        message: 'Please enter a valid title, positive amount, and date.',
      });
      return;
    }

    if (editExpenseForm.expense_date > todayLocalIso) {
      showToast({
        type: 'warning',
        title: 'Invalid Expense Date',
        message: 'Expense date cannot be in the future.',
      });
      return;
    }

    setExpenseSaving(true);
    try {
      const title = editExpenseForm.title.trim();
      await api.patch(`families/expenses/${editingExpense.id}/`, {
        title,
        category: editExpenseForm.category,
        amount: Number(editExpenseForm.amount),
        expense_date: editExpenseForm.expense_date,
        description: editExpenseForm.description.trim(),
        paid_by: editExpenseForm.paid_by
          ? Number(editExpenseForm.paid_by)
          : currentUser?.id,
      });

      setEditingExpense(null);
      await fetchExpenses();
      showToast({
        type: 'success',
        title: 'Expense Updated',
        message: `"${title}" has been updated.`,
      });
    } catch (error) {
      logSafeApiError('Error updating expense', error);
      showToast({
        type: 'error',
        title: 'Update Failed',
        message: formatApiError(error, 'Failed to update expense.'),
      });
    } finally {
      setExpenseSaving(false);
    }
  };

  // Notification Action
  const markNotificationAsRead = async (notificationId) => {
    try {
      await api.patch(`families/notifications/${notificationId}/`, { is_read: true });
      setNotifications((prev) =>
        prev.map((n) => (n.id === notificationId ? { ...n, is_read: true } : n))
      );
      showToast({
        type: 'success',
        title: 'Marked as Read',
        message: 'Notification cleared from your unread count.',
      });
    } catch (error) {
      logSafeApiError('Error marking notification read', error);
      showToast({
        type: 'error',
        title: 'Action Failed',
        message: formatApiError(error, 'Could not mark notification as read.'),
      });
    }
  };

  // Family Onboarding & Invitation Handlers
  const handleCreateFamily = async (e) => {
    e.preventDefault();
    if (!newFamilyName.trim()) return;
    setFamilyCreateLoading(true);
    try {
      const createdName = newFamilyName.trim();
      await api.post('families/', { name: createdName });
      const response = await api.get('profile/');
      setCurrentUser(response.data);
      setNewFamilyName('');
      await Promise.all([
        fetchFamilyMembers(),
        fetchAssets(),
        fetchExpenses(),
        fetchNotifications(),
      ]);
      showToast({
        type: 'success',
        title: 'Family Workspace Ready',
        message: `"${createdName}" has been created.`,
      });
    } catch (error) {
      logSafeApiError('Error creating family', error);
      showToast({
        type: 'error',
        title: 'Workspace Creation Failed',
        message: formatApiError(error, 'Failed to create family space.'),
      });
    } finally {
      setFamilyCreateLoading(false);
    }
  };

  const handleSubmitJoinRequest = async (e) => {
    e.preventDefault();
    if (!joinCode.trim()) return;
    setJoinLoading(true);
    try {
      await api.post('families/join-requests/', {
        code: joinCode.trim(),
        invitation_code: joinCode.trim(),
      });
      const successMsg = 'Join request sent successfully! Awaiting administrator approval.';
      setJoinMessage(successMsg);
      showToast({
        type: 'success',
        title: 'Request Submitted',
        message: successMsg,
      });
    } catch (error) {
      logSafeApiError('Error joining family', error);
      const errMsg = formatApiError(error, 'Failed to join family. Check invitation code.');
      setJoinMessage(errMsg);
      showToast({
        type: 'reject',
        title: 'Join Request Rejected',
        message: errMsg,
      });
    } finally {
      setJoinLoading(false);
    }
  };

  const handleGenerateInvitation = async () => {
    setInvitationLoading(true);
    try {
      const response = await api.post('families/invitations/');
      setInvitationData(response.data);
      showToast({
        type: 'success',
        title: 'Invitation Generated',
        message: 'Share this 7-day code with your family member.',
      });
    } catch (error) {
      logSafeApiError('Error generating invitation', error);
      showToast({
        type: 'error',
        title: 'Permission Denied',
        message: formatApiError(error, 'Only family administrators can generate invitation codes.'),
      });
    } finally {
      setInvitationLoading(false);
    }
  };

  const handleDeactivateInvitation = () => {
    if (!invitationData?.id) return;
    openConfirm({
      tone: 'warning',
      title: 'Deactivate Invitation Code?',
      message: 'No new family member will be able to use this code once deactivated.',
      confirmText: 'Deactivate Code',
      onConfirm: async () => {
        try {
          await api.post(`families/invitations/${invitationData.id}/deactivate/`);
          setInvitationData((prev) => ({ ...prev, is_active: false }));
          showToast({
            type: 'success',
            title: 'Invitation Deactivated',
            message: 'This invitation code is no longer active.',
          });
        } catch (error) {
          logSafeApiError('Error deactivating invitation', error);
          showToast({
            type: 'error',
            title: 'Deactivation Failed',
            message: formatApiError(error, 'Could not deactivate invitation.'),
          });
        }
      },
    });
  };

  const handleApproveRequest = async (requestId) => {
    const req = joinRequests.find((r) => r.id === requestId);
    try {
      await api.post(`families/join-requests/${requestId}/approve/`);
      setJoinRequests((prev) => prev.filter((r) => r.id !== requestId));
      await fetchFamilyMembers();
      showToast({
        type: 'success',
        title: 'Member Approved',
        message: `${req?.username ? `@${req.username}` : 'Member'} has been added to your family workspace.`,
      });
    } catch (error) {
      logSafeApiError('Error approving request', error);
      showToast({
        type: 'error',
        title: 'Approval Failed',
        message: formatApiError(error, 'Failed to approve member request.'),
      });
    }
  };

  const handleRejectRequest = (requestId) => {
    const req = joinRequests.find((r) => r.id === requestId);
    openConfirm({
      tone: 'danger',
      title: 'Reject Join Request?',
      message: `Decline ${req?.username ? `@${req.username}'s` : 'this'} request to join your family workspace?`,
      confirmText: 'Reject Request',
      onConfirm: async () => {
        try {
          await api.post(`families/join-requests/${requestId}/reject/`);
          setJoinRequests((prev) => prev.filter((r) => r.id !== requestId));
          showToast({
            type: 'reject',
            title: 'Join Request Rejected',
            message: `${req?.username ? `@${req.username}'s` : 'The'} membership request was rejected.`,
          });
        } catch (error) {
          logSafeApiError('Error rejecting request', error);
          showToast({
            type: 'error',
            title: 'Rejection Failed',
            message: formatApiError(error, 'Failed to reject join request.'),
          });
        }
      },
    });
  };

  // Public Welcome Page
  if (currentPath === '/') {
    return (
      <LandingPage
        isAuthenticated={isLoggedIn}
        onLoginClick={() => navigateTo('/login')}
        onRegisterClick={() => navigateTo('/register')}
        onDashboardClick={() => navigateTo('/dashboard')}
      />
    );
  }

  // Render Initial App Loading Screen
  if (checkingLogin) {
    return (
      <div style={{ display: 'grid', placeItems: 'center', minHeight: '100vh', background: '#f3f5f9', fontWeight: 'bold' }}>
        Loading HomeMemory...
      </div>
    );
  }

  // Render Auth Screens
  if (!isLoggedIn) {
    if (showRegister || currentPath === '/register') {
      return (
        <Register
          key={`register-${authResetKey}`}
          onRegistered={() => navigateTo('/login')}
          onShowLogin={() => navigateTo('/login')}
        />
      );
    }
    return (
      <>
        <Login
          key={`login-${authResetKey}`}
          onLogin={handleLogin}
          onShowRegister={() => navigateTo('/register')}
        />
        <ToastContainer toasts={toasts} onDismiss={dismissToast} />
      </>
    );
  }

  // First-time family setup when user has no family
  if (currentUser && !currentUser.family) {
    return (
      <div className="login-page">
        <div className="login-card" style={{ maxWidth: '480px' }}>
          <div className="login-logo">
            <Icons.LogoHouse />
          </div>
          <h1>Welcome to HomeMemory</h1>
          <p className="login-subtitle">Choose how you want to get started with your family workspace.</p>

          <form onSubmit={handleCreateFamily}>
            <label htmlFor="create-family-name">Create a New Family Space</label>
            <input
              id="create-family-name"
              name="family_name"
              type="text"
              value={newFamilyName}
              onChange={(e) => setNewFamilyName(e.target.value)}
              placeholder="e.g. Yadul Family"
              required
            />
            <button type="submit" disabled={familyCreateLoading}>
              {familyCreateLoading ? 'Creating...' : 'Create Family Space'}
            </button>
          </form>

          <div style={{ borderTop: '1px solid #edf0f5', margin: '24px 0 20px' }} />

          <form onSubmit={handleSubmitJoinRequest}>
            <label htmlFor="join-invite-code">Or Join an Existing Family Space</label>
            <input
              id="join-invite-code"
              name="invitation_code"
              type="text"
              value={joinCode}
              onChange={(e) => setJoinCode(e.target.value)}
              placeholder="Enter 32-character invitation code"
              required
            />
            <button type="submit" disabled={joinLoading} style={{ background: '#00ba88' }}>
              {joinLoading ? 'Joining...' : 'Request to Join'}
            </button>
          </form>
          {joinMessage && <p style={{ fontSize: '13px', marginTop: '12px', color: '#16a34a' }}>{joinMessage}</p>}
          <div style={{ marginTop: '20px', textAlign: 'center' }}>
            <button
              type="button"
              onClick={handleLogout}
              style={{
                background: '#ffffff',
                color: '#64748b',
                border: '1px solid #e2e8f0',
                padding: '10px 20px',
                borderRadius: '8px',
                cursor: 'pointer',
                width: '100%',
              }}
            >
              Back
            </button>
          </div>
        </div>
        <ToastContainer toasts={toasts} onDismiss={dismissToast} />
        <ConfirmDialog
          dialog={confirmDialog}
          onCancel={closeConfirm}
          onConfirm={handleConfirmProceed}
          isProcessing={confirmProcessing}
        />
      </div>
    );
  }

  // User display name & role
  const userFullName =
    `${currentUser?.first_name || ''} ${currentUser?.last_name || ''}`.trim() ||
    currentUser?.username ||
    'Family Member';
  const userFirstName = currentUser?.first_name || currentUser?.username || 'User';
  const userRole = currentUser?.family_role || (currentUser?.is_family_admin ? 'Admin' : 'Member');
  const userInitial = userFirstName.charAt(0).toUpperCase();

  // Current formatted date for topbar
  const formattedTodayDate = todayStart.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
  });

  // Featured Asset Calculation for Dashboard
  const featuredAsset = assets.length > 0 ? assets[topProductIndex % assets.length] : null;

  return (
    <div className="hm-outer-wrap">
      <div className="hm-app-container">
        {/* LEFT SIDEBAR */}
        <aside className={`hm-sidebar-new ${isSidebarOpen ? 'sidebar-open' : ''}`}>
          <div>
            {/* Logo */}
            <div className="hm-brand-row" onClick={() => openDashboardPage('Overview')}>
              <div className="hm-brand-logo-icon">
                <Icons.LogoHouse />
              </div>
              <div className="hm-brand-title">
                Home<span>Memory</span>
              </div>
            </div>

            {/* Workspace Selector */}
            <div className="hm-workspace-pill" onClick={() => openDashboardPage('Family')}>
              <div className="hm-workspace-left">
                <div className="hm-workspace-avatar">{userInitial}</div>
                <div className="hm-workspace-text">
                  <span className="hm-workspace-name">
                    {currentUser?.family_name || 'Family Workspace'}
                  </span>
                  <span className="hm-workspace-sub">Family space</span>
                </div>
              </div>
              <div className="hm-workspace-chevron">
                <Icons.ChevronDown />
              </div>
            </div>

            {/* Navigation links */}
            <nav className="hm-nav-group">
              {navItems.map((item) => (
                <button
                  key={item.name}
                  className={`hm-nav-btn ${page === item.name ? 'active' : ''}`}
                  onClick={() => openDashboardPage(item.name)}
                >
                  <span className="hm-nav-icon">{item.icon}</span>
                  <span>{item.name}</span>
                  {item.name === 'Notifications' && unreadNotificationsCount > 0 && (
                    <span className="hm-nav-badge">{unreadNotificationsCount}</span>
                  )}
                </button>
              ))}
            </nav>
          </div>

          {/* Sidebar Footer User info */}
          <div className="hm-sidebar-footer">
            <div className="hm-sidebar-user-pill">
              <div className="hm-dark-circle-avatar">{userInitial}</div>
              <div className="hm-user-info-text">
                <span className="hm-user-name">{userFullName}</span>
                <span className="hm-user-role">{userRole}</span>
              </div>
            </div>
          </div>
        </aside>
        {isSidebarOpen && (
          <button
            className="hm-sidebar-overlay"
            onClick={() => setIsSidebarOpen(false)}
            aria-label="Close navigation menu"
          />
        )}

        {/* MAIN DISPLAY AREA */}
        <main className="hm-main-area">
          {/* TOPBAR */}
          <header className="hm-topbar-new">
            <button
              className="hm-menu-toggle"
              onClick={() => setIsSidebarOpen(!isSidebarOpen)}
              aria-label={isSidebarOpen ? 'Close navigation menu' : 'Open navigation menu'}
            >
              {isSidebarOpen ? '✕' : '☰'}
            </button>
            <div className="hm-topbar-left">
              <div className="hm-date-pill">
                <Icons.Calendar />
                <span>{formattedTodayDate}</span>
              </div>
              <h1 className="hm-greeting">Hello, {userFirstName}</h1>
            </div>

            <div className="hm-topbar-right">
              {/* Notification Bell */}
              <button
                className="hm-bell-btn"
                aria-label="Notifications"
                onClick={() => openDashboardPage('Notifications')}
              >
                <Icons.Notifications />
                {unreadNotificationsCount > 0 && <span className="hm-bell-dot" />}
              </button>

              {/* Profile Pill */}
              <div className="hm-top-user-pill">
                <div className="hm-dark-circle-avatar">{userInitial}</div>
                <div className="hm-user-info-text">
                  <span className="hm-user-name" style={{ fontSize: '12px' }}>
                    {userFullName}
                  </span>
                  <span className="hm-user-role" style={{ fontSize: '10px' }}>
                    {userRole}
                  </span>
                </div>
              </div>

              {/* Logout Button */}
              <button className="hm-logout-pill" onClick={handleLogout}>
                <Icons.Logout />
                <span>Logout</span>
              </button>
            </div>
          </header>

          {/* CONTENT ROUTING */}
          <div className="hm-content-pad">
            {page === 'Overview' ? (
              <>
                {/* ROW 1: HOME ANALYTICS + PRODUCTS AVAILABILITY */}
                <div className="hm-grid-top-row">
                  {/* Left Column: Home analytics (3 cards) */}
                  <div>
                    <div className="hm-section-hdr">
                      <h2 className="hm-section-title">Home analytics</h2>
                    </div>

                    <div className="hm-analytics-cards">
                      {/* Card 1: Assets */}
                      <div className="hm-card-white" onClick={() => openDashboardPage('My assets')} style={{ cursor: 'pointer' }}>
                        <div>
                          <div className="hm-metric-top">
                            <div className="hm-metric-icon-wrap">
                              <div className="hm-black-circle-icon">
                                <Icons.Assets />
                              </div>
                              <div className="hm-metric-label-group">
                                <div className="hm-metric-title">Assets</div>
                                <div className="hm-metric-sub">In collection</div>
                              </div>
                            </div>
                            <span className="hm-metric-chevron">›</span>
                          </div>

                          <div className="hm-metric-mid">
                            <span className="hm-metric-value">{assets.length}</span>
                            <span className="hm-badge-pill hm-badge-green">In Catalog</span>
                          </div>
                        </div>

                        <div className="hm-metric-footer">
                          <span>{assets.filter((a) => a.ownershipType === 'shared').length} shared</span>
                          <span>{assets.filter((a) => a.ownershipType !== 'shared').length} personal</span>
                        </div>
                      </div>

                      {/* Card 2: Expenses */}
                      <div className="hm-card-white" onClick={() => openDashboardPage('Expenses')} style={{ cursor: 'pointer' }}>
                        <div>
                          <div className="hm-metric-top">
                            <div className="hm-metric-icon-wrap">
                              <div className="hm-black-circle-icon">
                                <Icons.Expenses />
                              </div>
                              <div className="hm-metric-label-group">
                                <div className="hm-metric-title">Expenses</div>
                                <div className="hm-metric-sub">Tracked</div>
                              </div>
                            </div>
                            <span className="hm-metric-chevron">›</span>
                          </div>

                          <div className="hm-metric-mid">
                            <span className="hm-metric-value">₹{totalExpenses.toLocaleString('en-IN')}</span>
                            <span className="hm-badge-pill hm-badge-green">Active</span>
                          </div>
                        </div>

                        <div className="hm-metric-footer">
                          <span>{expenses.length} entries</span>
                          <span>Total spend</span>
                        </div>
                      </div>

                      {/* Card 3: Tasks */}
                      <div className="hm-card-white" onClick={() => openDashboardPage('Maintenance')} style={{ cursor: 'pointer' }}>
                        <div>
                          <div className="hm-metric-top">
                            <div className="hm-metric-icon-wrap">
                              <div className="hm-black-circle-icon">
                                <Icons.Maintenance />
                              </div>
                              <div className="hm-metric-label-group">
                                <div className="hm-metric-title">Tasks</div>
                                <div className="hm-metric-sub">Maintenance</div>
                              </div>
                            </div>
                            <span className="hm-metric-chevron">›</span>
                          </div>

                          <div className="hm-metric-mid">
                            <span className="hm-metric-value">{openTasks}</span>
                            <span className="hm-badge-pill hm-badge-amber">Pending</span>
                          </div>
                        </div>

                        <div className="hm-metric-footer">
                          <span>{completedTasks} completed</span>
                          <span>{tasks.length} total</span>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Right Column: Products availability */}
                  <div className="hm-card-availability" onClick={() => openDashboardPage('Warranties')} style={{ cursor: 'pointer' }}>
                    <div>
                      <div className="hm-avail-header">
                        <span className="hm-avail-title">Warranty coverage</span>
                        <span className="hm-metric-chevron">›</span>
                      </div>

                      <div className="hm-avail-big">
                        {activeWarrantiesCount} <span>of {assets.length}</span>
                      </div>
                      <div className="hm-avail-sub">under active warranty</div>

                      <div className="hm-progress-bar-track">
                        <div
                          className="hm-progress-bar-fill"
                          style={{
                            width: `${assets.length > 0 ? Math.min((activeWarrantiesCount / assets.length) * 100, 100) : 0}%`,
                          }}
                        />
                      </div>
                    </div>

                    {/* Strip of device icons */}
                    <div className="hm-avail-device-strip">
                      {assets.slice(0, 4).map((a) => (
                        <div className="hm-avail-device-box" key={a.id} title={a.name}>
                          {a.icon}
                        </div>
                      ))}
                      {assets.length === 0 && (
                        <>
                          <div className="hm-avail-device-box">💻</div>
                          <div className="hm-avail-device-box">🧊</div>
                          <div className="hm-avail-device-box">🛋️</div>
                          <div className="hm-avail-device-box">🚗</div>
                        </>
                      )}
                    </div>
                  </div>
                </div>

                {/* WARRANTY ALERT CARDS */}
                <div className="hm-warranty-alert-grid">

                  <button
                    type="button"
                    className="hm-warranty-alert-card expired"
                    onClick={() =>
                      openDashboardPage('Warranties', {
                        warrantyStatus: 'expired',
                        clearWarrantySearch: true,
                      })
                    }
                  >
                    <div className="hm-warranty-alert-top">
                      <span>Expired Warranties</span>
                      <span aria-hidden="true">⚠️</span>
                    </div>
                    <div className="hm-warranty-alert-count">
                      {warrantyStats.expiredCount}
                    </div>
                    <div className="hm-warranty-alert-description">
                      Assets with expired coverage
                    </div>
                    <div className="hm-warranty-alert-preview">
                      {warrantyStats.expired.length > 0
                        ? warrantyStats.expired.slice(0, 2).map((asset) => asset.name).join(' · ')
                        : 'No expired warranties'}
                    </div>
                  </button>

                  <button
                    type="button"
                    className="hm-warranty-alert-card expiring"
                    onClick={() =>
                      openDashboardPage('Warranties', {
                        warrantyStatus: 'expiring_soon',
                        clearWarrantySearch: true,
                      })
                    }
                  >
                    <div className="hm-warranty-alert-top">
                      <span>Expiring Soon</span>
                      <span aria-hidden="true">🛡️</span>
                    </div>
                    <div className="hm-warranty-alert-count">
                      {warrantyStats.expiringSoonCount}
                    </div>
                    <div className="hm-warranty-alert-description">
                      Warranties expiring within 30 days
                    </div>
                    <div className="hm-warranty-alert-preview">
                      {warrantyStats.expiringSoon.length > 0
                        ? warrantyStats.expiringSoon.slice(0, 2).map((asset) => asset.name).join(' · ')
                        : 'No upcoming expirations'}
                    </div>
                  </button>

                </div>

                {/* ROW 2: ASSETS BY CATEGORY | MAINTENANCE COMPLETION RATE | FEATURED ASSETS */}
                <div className="hm-grid-mid-row">
                  {/* Card 1: Assets by category */}
                  <div className="hm-card-white">
                    <div className="hm-metric-top">
                      <span className="hm-avail-title">Assets by category</span>
                      <span className="hm-metric-chevron" onClick={() => openDashboardPage('My assets')} style={{ cursor: 'pointer' }}>›</span>
                    </div>

                    <div className="hm-cat-chart-wrap">
                      <div className="hm-cat-bar-col">
                        <span className="hm-cat-count-pill">{categoryCounts.electronics}</span>
                        <div
                          className="hm-cat-bar"
                          style={{
                            height: `${Math.max((categoryCounts.electronics / maxCategoryCount) * 80, 10)}px`,
                            background: '#0f172a',
                          }}
                        />
                        <span className="hm-cat-label">Elec</span>
                      </div>

                      <div className="hm-cat-bar-col">
                        <span className="hm-cat-count-pill">{categoryCounts.appliances}</span>
                        <div
                          className="hm-cat-bar"
                          style={{
                            height: `${Math.max((categoryCounts.appliances / maxCategoryCount) * 80, 10)}px`,
                            background: '#cbd5e1',
                          }}
                        />
                        <span className="hm-cat-label">Appli</span>
                      </div>

                      <div className="hm-cat-bar-col">
                        <span className="hm-cat-count-pill">{categoryCounts.furniture}</span>
                        <div
                          className="hm-cat-bar"
                          style={{
                            height: `${Math.max((categoryCounts.furniture / maxCategoryCount) * 80, 10)}px`,
                            background: '#94a3b8',
                          }}
                        />
                        <span className="hm-cat-label">Furn</span>
                      </div>

                      <div className="hm-cat-bar-col">
                        <span className="hm-cat-count-pill">{categoryCounts.vehicles}</span>
                        <div
                          className="hm-cat-bar"
                          style={{
                            height: `${Math.max((categoryCounts.vehicles / maxCategoryCount) * 80, 10)}px`,
                            background: '#64748b',
                          }}
                        />
                        <span className="hm-cat-label">Veh</span>
                      </div>

                      <div className="hm-cat-bar-col">
                        <span className="hm-cat-count-pill">{categoryCounts.other}</span>
                        <div
                          className="hm-cat-bar"
                          style={{
                            height: `${Math.max((categoryCounts.other / maxCategoryCount) * 80, 10)}px`,
                            background: '#00ba88',
                          }}
                        />
                        <span className="hm-cat-label">Other</span>
                      </div>
                    </div>

                    <div className="hm-cat-legend">
                      <div className="hm-cat-legend-item">
                        <span className="hm-dot hm-dot-black" />
                        <span>Electronics</span>
                      </div>
                      <div className="hm-cat-legend-item">
                        <span className="hm-dot hm-dot-gray" />
                        <span>Appliances</span>
                      </div>

                      <div className="hm-cat-legend-item">
                        <span className="hm-dot hm-dot-gray" />
                        <span>Furniture</span>
                      </div>

                      <div className="hm-cat-legend-item">
                        <span className="hm-dot hm-dot-gray" />
                        <span>Vehicles</span>
                      </div>

                      <div className="hm-cat-legend-item">
                        <span className="hm-dot hm-dot-green" />
                        <span>Other</span>
                      </div>
                    </div>
                  </div>

                  {/* Card 2: Maintenance Completion Rate */}
                  <div className="hm-card-white">
                    <div className="hm-metric-top">
                      <span className="hm-avail-title">Maintenance Completion Rate</span>
                      <span className="hm-metric-chevron" onClick={() => openDashboardPage('Maintenance')} style={{ cursor: 'pointer' }}>›</span>
                    </div>

                    <div className="hm-gauge-box">
                      <svg className="hm-gauge-svg" viewBox="0 0 100 50">
                        {/* Background Arc */}
                        <path
                          d="M 10 50 A 40 40 0 0 1 90 50"
                          fill="none"
                          stroke="#eef2f6"
                          strokeWidth="8"
                          strokeLinecap="round"
                        />
                        {/* Active Emerald Arc */}
                        <path
                          d="M 10 50 A 40 40 0 0 1 90 50"
                          fill="none"
                          stroke="#00ba88"
                          strokeWidth="8"
                          strokeLinecap="round"
                          strokeDasharray="125.66"
                          strokeDashoffset={125.66 * (1 - taskResolutionRate / 100)}
                          style={{ transition: 'stroke-dashoffset 0.6s ease' }}
                        />
                      </svg>

                      <div className="hm-gauge-center-text">
                        <div className="hm-gauge-percent">{taskResolutionRate}%</div>
                        <div className="hm-gauge-sub">tasks resolved</div>
                      </div>
                    </div>

                    <div className="hm-gauge-footer">
                      <span>Tasks: {completedTasks} done</span>
                      <span>Pending: {openTasks}</span>
                    </div>
                  </div>

                  {/* Card 3: Featured Family Assets showcase */}
                  <div className="hm-card-white">
                    <div className="hm-metric-top">
                      <span className="hm-avail-title">Featured Family Assets</span>
                      {assets.length > 1 && (
                        <div className="hm-hdr-controls">
                          <button
                            className="hm-icon-arrow-btn"
                            aria-label="Previous Asset"
                            onClick={() =>
                              setTopProductIndex((prev) => (prev > 0 ? prev - 1 : assets.length - 1))
                            }
                          >
                            ‹
                          </button>
                          <button
                            className="hm-icon-arrow-btn"
                            aria-label="Next Asset"
                            onClick={() => setTopProductIndex((prev) => (prev + 1) % assets.length)}
                          >
                            ›
                          </button>
                        </div>
                      )}
                    </div>

                    {featuredAsset ? (
                      <div className="hm-top-prod-card-body">
                        <div className="hm-prod-thumb-box">
                          {featuredAsset.icon}
                        </div>
                        <div className="hm-prod-details">
                          <div className="hm-prod-name">
                            {featuredAsset.name}
                          </div>
                          <div className="hm-prod-meta-row">
                            <span className="hm-prod-cat">
                              {featuredAsset.category}
                            </span>
                            <span className="hm-prod-price">
                              ₹{Number(featuredAsset.price || 0).toLocaleString('en-IN')}
                            </span>
                          </div>
                        </div>
                      </div>
                    ) : (
                      <div style={{ textAlign: 'center', color: '#94a3b8', padding: '24px 0', fontSize: '13px' }}>
                        No family assets registered yet.
                      </div>
                    )}

                    {assets.length > 1 && (
                      <div className="hm-prod-pagination">
                        {assets.slice(0, 5).map((_, idx) => (
                          <button
                            key={idx}
                            className={`hm-dot-num ${topProductIndex % assets.length === idx ? 'active' : ''}`}
                            onClick={() => setTopProductIndex(idx)}
                          >
                            {idx + 1}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                {/* AI / AUTOMATED HOME INSIGHTS SECTION */}
                <div className="hm-card-white" style={{ marginTop: '20px' }}>
                  <div className="hm-metric-top" style={{ marginBottom: '12px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ fontSize: '16px' }}>🤖</span>
                      <span className="hm-avail-title" style={{ fontSize: '15px' }}>AI Home Insights</span>
                    </div>

                  </div>

                  <div className="hm-insights-grid">
                    {homeInsights.map((insight, idx) => (
                      <div
                        key={idx}
                        style={{
                          background: '#f8fafc',
                          border: '1px solid #edf0f5',
                          borderRadius: '12px',
                          padding: '12px 14px',
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                          <span>{insight.icon}</span>
                          <strong style={{ fontSize: '13px', color: '#0f172a' }}>{insight.title}</strong>
                        </div>
                        <p style={{ margin: 0, fontSize: '12px', color: '#64748b', lineHeight: '1.4' }}>
                          {insight.text}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>

                {/* ROW 3: RECENT ASSETS TABLE */}
                <div className="hm-table-card">
                  <div className="hm-table-header-row">
                    <h2 className="hm-table-title">Recently Added Assets</h2>
                    <button className="hm-add-order-btn" onClick={() => setShowAdd(true)}>
                      + Add Asset ›
                    </button>
                  </div>

                  <div className="hm-table-wrap">
                    <table className="hm-clean-table">
                      <thead>
                        <tr>
                          <th>ITEM</th>
                          <th>ASSET ID</th>
                          <th>PURCHASE DATE</th>
                          <th>OWNER</th>
                          <th>CATEGORY</th>
                          <th>WARRANTY STATUS</th>
                          <th>PURCHASE PRICE</th>
                        </tr>
                      </thead>
                      <tbody>
                        {assets.map((asset) => {
                          const expDate = asset.warrantyExpiry ? new Date(asset.warrantyExpiry + 'T00:00:00') : null;
                          const isExpired = expDate ? expDate < todayStart : false;
                          const isExpiringSoon = expDate && !isExpired ? (expDate - todayStart) / (1000 * 60 * 60 * 24) <= 30 : false;

                          const statusText = !expDate
                            ? 'No Date Added'
                            : isExpired
                              ? 'Expired'
                              : isExpiringSoon
                                ? 'Expiring Soon'
                                : 'Active';

                          const statusClass = !expDate
                            ? 'hm-badge-neutral'
                            : isExpired
                              ? 'hm-badge-red'
                              : isExpiringSoon
                                ? 'hm-badge-amber'
                                : 'hm-badge-green';

                          return (
                            <tr key={asset.id}>
                              <td>
                                <div className="hm-table-item-cell">
                                  <div className="hm-table-thumb">{asset.icon}</div>
                                  <div>
                                    <span className="hm-table-item-name">{asset.name}</span>
                                    <span className="hm-table-item-sub">{asset.brand || 'Household'}</span>
                                  </div>
                                </div>
                              </td>
                              <td className="hm-table-code">#ASSET-{asset.id}</td>
                              <td className="hm-table-date">{asset.purchaseDate || 'N/A'}</td>
                              <td className="hm-table-customer">
                                {asset.ownershipType === 'shared' ? 'Shared Family Asset' : asset.owner}
                              </td>
                              <td>{asset.category}</td>
                              <td>
                                <span className={`hm-badge-pill ${statusClass}`}>
                                  {statusText}
                                </span>
                              </td>
                              <td className="hm-table-price">
                                {asset.price !== null && asset.price !== undefined && asset.price !== ''
                                  ? `₹${Number(asset.price).toLocaleString('en-IN')}`
                                  : 'Not recorded'}
                              </td>
                            </tr>
                          );
                        })}

                        {assets.length === 0 && (
                          <tr>
                            <td colSpan="7" style={{ textAlign: 'center', padding: '30px', color: '#94a3b8' }}>
                              No items in your collection yet. Click "+ Add Asset ›" above to register an asset!
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
              </>
            ) : page === 'My assets' ? (
              /* MY ASSETS SUBPAGE */
              <div className="hm-subpage-card">
                <div className="hm-page-title-row">
                  <div>
                    <h2>Family Belongings &amp; Assets</h2>
                    <p style={{ margin: '4px 0 0', color: '#8b95a5', fontSize: '13px' }}>
                      Track, edit, and categorize physical items owned by your household.
                    </p>
                  </div>
                  <div className="hm-assets-toolbar">
                    {/* Family Member Filter */}
                    <select
                      id="asset-member-filter"
                      name="selectedMember"
                      aria-label="Filter assets by family member"
                      className="hm-filter-select"
                      value={selectedMember}
                      onChange={(e) => setSelectedMember(e.target.value)}
                    >
                      <option value="All">All Assets</option>
                      <option value="shared">Shared Family Assets</option>
                      {familyMembers.map((m) => (
                        <option key={m.id} value={m.username}>
                          {`${m.first_name || ''} ${m.last_name || ''}`.trim() || m.username} ({m.family_role || 'member'})
                        </option>
                      ))}
                    </select>

                    <div className="hm-search-bar">
                      <Icons.Search />
                      <input
                        id="asset-search-input"
                        name="assetSearch"
                        aria-label="Search assets by name or brand"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        placeholder="Search assets by name or brand..."
                      />
                    </div>
                    <button className="hm-btn-primary" onClick={() => setShowAdd(true)}>
                      + Add Asset
                    </button>
                  </div>
                </div>

                {assetsLoading && (
                  <div style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}>
                    Loading family assets...
                  </div>
                )}

                {assetsError && (
                  <div style={{ textAlign: 'center', padding: '20px', color: '#ef4444' }}>
                    {assetsError}{' '}
                    <button className="hm-btn-secondary" onClick={fetchAssets} style={{ marginLeft: '10px', fontSize: '12px' }}>
                      Retry
                    </button>
                  </div>
                )}

                {!assetsLoading && (
                  <div className="hm-table-wrap">
                    <table className="hm-clean-table">
                      <thead>
                        <tr>
                          <th>ITEM</th>
                          <th>CATEGORY</th>
                          <th>OWNER</th>
                          <th>PURCHASE DATE</th>
                          <th>PRICE</th>
                          <th>WARRANTY</th>
                          <th style={{ textAlign: 'right' }}>ACTIONS</th>
                        </tr>
                      </thead>
                      <tbody>
                        {filteredAssets.map((asset) => (
                          <tr key={asset.id}>
                            <td>
                              <div className="hm-table-item-cell">
                                <div className="hm-table-thumb">{asset.icon}</div>
                                <div>
                                  <span className="hm-table-item-name">{asset.name}</span>
                                  <span className="hm-table-item-sub">{asset.brand || 'No brand'}</span>
                                </div>
                              </div>
                            </td>
                            <td>
                              <span className="hm-badge-pill" style={{ background: '#f1f5f9', color: '#475569' }}>
                                {asset.category}
                              </span>
                            </td>
                            <td className="hm-table-customer">{asset.owner}</td>
                            <td className="hm-table-date">{asset.purchaseDate || 'Not specified'}</td>
                            <td className="hm-table-price">
                              ₹{Number(asset.price || 0).toLocaleString('en-IN')}
                            </td>
                            <td>
                              <span className="hm-badge-pill hm-badge-green">{asset.warranty}</span>
                            </td>
                            <td style={{ textAlign: 'right', whiteSpace: 'nowrap' }}>
                              {(() => {
                                const isOwner = asset.ownerId === currentUser?.id;
                                const isShared = asset.ownershipType === 'shared';

                                const canEdit = isShared || isOwner;
                                const canDelete = isShared
                                  ? currentUser?.is_family_admin
                                  : isOwner;

                                return (
                                  <>
                                    {canEdit && (
                                      <button
                                        className="hm-btn-secondary"
                                        style={{
                                          padding: '4px 10px',
                                          fontSize: '11px',
                                          marginRight: '6px',
                                        }}
                                        onClick={() => startEditingAsset(asset)}
                                      >
                                        Edit
                                      </button>
                                    )}

                                    {canDelete && (
                                      <button
                                        className="hm-btn-secondary"
                                        style={{
                                          padding: '4px 10px',
                                          fontSize: '11px',
                                          color: '#ef4444',
                                        }}
                                        onClick={() => deleteAsset(asset.id)}
                                      >
                                        Delete
                                      </button>
                                    )}

                                    {!canEdit && !canDelete && (
                                      <span style={{ color: '#94a3b8', fontSize: '11px' }}>
                                        View only
                                      </span>
                                    )}
                                  </>
                                );
                              })()}
                            </td>
                          </tr>
                        ))}
                        {filteredAssets.length === 0 && (
                          <tr>
                            <td colSpan="7" style={{ textAlign: 'center', padding: '30px', color: '#94a3b8' }}>
                              No matching assets found.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            ) : page === 'Family' ? (
              /* FAMILY MEMBERS SUBPAGE */
              <div className="hm-subpage-card">
                <div className="hm-page-title-row">
                  <div>
                    <h2>{currentUser?.family_name?.trim() || 'Family Workspace'}</h2>
                    <p style={{ margin: '4px 0 0', color: '#8b95a5', fontSize: '13px' }}>
                      Members sharing this household operating space.
                    </p>
                  </div>
                  {currentUser?.is_family_admin && (
                    <button className="hm-btn-primary" onClick={handleGenerateInvitation} disabled={invitationLoading}>
                      {invitationLoading ? 'Generating...' : '+ Invite Member'}
                    </button>
                  )}
                </div>

                {/* Display Active/Generated Invitation with Expiry & Deactivate Controls */}
                {invitationData && (
                  <div className="hm-invite-banner">
                    <div className="hm-invite-banner-inner">
                      <div style={{ minWidth: 0 }}>
                        <strong style={{ color: '#166534', fontSize: '14px' }}>Invitation Code: </strong>
                        <span className="hm-invite-code-text">
                          {invitationData.code}
                        </span>
                        <div style={{ fontSize: '12px', color: '#475569', marginTop: '4px' }}>
                          Expires: {new Date(invitationData.expires_at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}
                          {' '}&bull; Status:{' '}
                          <span className={`hm-badge-pill ${invitationData.is_active ? 'hm-badge-green' : 'hm-badge-red'}`} style={{ padding: '2px 8px', fontSize: '11px' }}>
                            {invitationData.is_active ? 'Active' : 'Deactivated'}
                          </span>
                        </div>
                      </div>

                      <div className="hm-invite-actions">
                        <button
                          className="hm-btn-secondary"
                          style={{ padding: '5px 12px', fontSize: '12px' }}
                          onClick={async () => {
                            try {
                              await navigator.clipboard.writeText(invitationData.code);
                              showToast({
                                type: 'success',
                                title: 'Copied to Clipboard',
                                message: 'Invitation code copied. Share it with your family member.',
                              });
                            } catch {
                              showToast({
                                type: 'error',
                                title: 'Copy Failed',
                                message: 'Could not access clipboard. Please copy the code manually.',
                              });
                            }
                          }}
                        >
                          Copy Code
                        </button>
                        {invitationData.is_active && (
                          <button
                            className="hm-btn-secondary"
                            style={{ padding: '5px 12px', fontSize: '12px', color: '#ef4444' }}
                            onClick={handleDeactivateInvitation}
                          >
                            Deactivate Code
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                )}

                {familyLoading && (
                  <div style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}>
                    Loading family members...
                  </div>
                )}



                {familyError && (
                  <div style={{ textAlign: 'center', padding: '24px', color: '#ef4444' }}>
                    <p>{familyError}</p>
                    <button
                      className="hm-btn-secondary"
                      onClick={fetchFamilyMembers}
                      style={{ marginTop: '10px' }}
                    >
                      Try Again
                    </button>
                  </div>
                )}

                {!familyLoading && !familyError && familyMembers.length === 0 && (
                  <div style={{ textAlign: 'center', padding: '35px 20px', color: '#8b95a5' }}>
                    <div style={{ fontSize: '32px', marginBottom: '10px' }}>👨‍👩‍👧‍👦</div>
                    <h3 style={{ color: '#334155', marginBottom: '6px' }}>
                      No Family Members Yet
                    </h3>
                    <p style={{ fontSize: '13px' }}>
                      Family members will appear here when they join your workspace.
                    </p>
                  </div>
                )}

                {!familyLoading && !familyError && familyMembers.length > 0 && (
                  <div className="hm-family-grid">
                    {familyMembers.map((member) => {
                      const memberName = `${member.first_name || ''} ${member.last_name || ''}`.trim() || member.username;
                      const memberRole = member.family_role || 'member';

                      const memberAssets = assets.filter(
                        (a) =>
                          a.ownerUsername?.toLowerCase() === member.username?.toLowerCase() ||
                          a.ownerId === member.id
                      );

                      const roleAvatars = {
                        father: '👨',
                        mother: '👩',
                        son: '🧑',
                        daughter: '👧',
                      };

                      return (
                        <div className="hm-family-card" key={member.id}>
                          <div className="hm-family-card-avatar">
                            {roleAvatars[memberRole.toLowerCase()] || '👤'}
                          </div>
                          <div className="hm-family-card-name">{memberName}</div>
                          <div className="hm-family-card-role">{memberRole}</div>
                          <div className="hm-family-asset-count">
                            {memberAssets.length} personal assets
                          </div>
                          <button
                            className="hm-btn-secondary"
                            style={{ width: '100%', fontSize: '12px' }}
                            onClick={() => {
                              setSelectedMember(member.username);
                              openDashboardPage('My assets');
                            }}
                          >
                            View Items
                          </button>
                        </div>
                      );
                    })}
                  </div>
                )}

                {/* Pending Join Requests for Administrator */}
                {currentUser?.is_family_admin && (
                  <div style={{ marginTop: '28px', borderTop: '1px solid #edf0f5', paddingTop: '20px' }}>
                    <h3 style={{ fontSize: '16px', fontWeight: '800', color: '#0f172a', marginBottom: '14px' }}>
                      Pending Join Requests ({joinRequests.length})
                    </h3>

                    {joinRequestsLoading && (
                      <p style={{ color: '#64748b', fontSize: '13px' }}>Checking pending join requests...</p>
                    )}

                    {!joinRequestsLoading && joinRequests.length === 0 && (
                      <p style={{ color: '#8b95a5', fontSize: '13px' }}>No pending membership requests.</p>
                    )}

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      {joinRequests.map((req) => {
                        const parsedRequestDate = req.requested_at ? new Date(req.requested_at) : null;
                        const requestDateLabel =
                          parsedRequestDate && !Number.isNaN(parsedRequestDate.getTime())
                            ? parsedRequestDate.toLocaleDateString('en-IN', {
                              day: '2-digit',
                              month: 'short',
                              year: 'numeric',
                            })
                            : 'Recent';

                        return (
                          <div
                            key={req.id}
                            className="hm-join-request-card"
                          >
                            <div>
                              <strong style={{ fontSize: '13.5px', color: '#0f172a' }}>
                                {req.first_name} {req.last_name} (@{req.username})
                              </strong>
                              <div style={{ fontSize: '12px', color: '#8b95a5' }}>
                                Role: {req.family_role || 'member'} &bull; Requested on: {requestDateLabel}
                              </div>
                            </div>
                            <div className="hm-join-request-actions">
                              <button
                                className="hm-btn-emerald"
                                style={{ padding: '6px 14px', fontSize: '12px' }}
                                onClick={() => handleApproveRequest(req.id)}
                              >
                                Approve
                              </button>
                              <button
                                className="hm-btn-secondary"
                                style={{ padding: '6px 14px', fontSize: '12px', color: '#ef4444' }}
                                onClick={() => handleRejectRequest(req.id)}
                              >
                                Reject
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            ) : page === 'Maintenance' ? (
              /* MAINTENANCE SUBPAGE */
              <div className="hm-subpage-card">
                <div className="hm-page-title-row">
                  <div>
                    <h2>Maintenance</h2>
                    <p style={{ margin: '4px 0 0', color: '#8b95a5', fontSize: '13px' }}>
                      Keep track of servicing, repairs, and task history organized by household asset.
                    </p>
                  </div>
                  <button className="hm-btn-primary" onClick={() => openAddMaintenanceModal()}>
                    + Add Task
                  </button>
                </div>

                {/* Summary Cards */}
                <div className="hm-maint-summary-grid">
                  <div className="hm-maint-summary-card">
                    <span className="hm-maint-summary-label">Total Tasks</span>
                    <strong className="hm-maint-summary-value">{maintSummary.total}</strong>
                    <span className="hm-maint-summary-sub">All recorded items</span>
                  </div>
                  <div className="hm-maint-summary-card hm-maint-summary-amber">
                    <span className="hm-maint-summary-label">Pending</span>
                    <strong className="hm-maint-summary-value">{maintSummary.pending}</strong>
                    <span className="hm-maint-summary-sub">Awaiting start</span>
                  </div>
                  <div className="hm-maint-summary-card hm-maint-summary-blue">
                    <span className="hm-maint-summary-label">In Progress</span>
                    <strong className="hm-maint-summary-value">{maintSummary.inProgress}</strong>
                    <span className="hm-maint-summary-sub">Currently active</span>
                  </div>
                  <div className="hm-maint-summary-card hm-maint-summary-emerald">
                    <span className="hm-maint-summary-label">Completed</span>
                    <strong className="hm-maint-summary-value">{maintSummary.completed}</strong>
                    <span className="hm-maint-summary-sub">Maintenance history</span>
                  </div>
                </div>

                {/* Search & Status Filters */}
                <div className="hm-maint-controls">
                  <div className="hm-search-bar hm-maint-search">
                    <Icons.Search />
                    <input
                      id="maint-search-input"
                      name="maintSearch"
                      aria-label="Search maintenance by asset name or task title"
                      value={maintSearch}
                      onChange={(e) => setMaintSearch(e.target.value)}
                      placeholder="Search by asset name or task title..."
                    />
                  </div>

                  <div className="hm-maint-filter-pills" role="group" aria-label="Filter maintenance tasks by status">
                    {[
                      { id: 'all', label: `All (${maintSummary.total})` },
                      { id: 'pending', label: `Pending (${maintSummary.pending})` },
                      { id: 'in_progress', label: `In Progress (${maintSummary.inProgress})` },
                      { id: 'completed', label: `Completed (${maintSummary.completed})` },
                      { id: 'overdue', label: `Overdue (${maintSummary.overdue})` },
                    ].map((filterItem) => (
                      <button
                        key={filterItem.id}
                        type="button"
                        className={`hm-maint-filter-pill ${maintStatusFilter === filterItem.id ? 'active' : ''
                          }`}
                        onClick={() => setMaintStatusFilter(filterItem.id)}
                      >
                        {filterItem.label}
                      </button>
                    ))}
                  </div>
                </div>

                {maintenanceLoading && (
                  <div style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}>
                    Loading maintenance tasks...
                  </div>
                )}

                {maintenanceError && (
                  <div style={{ textAlign: 'center', padding: '20px', color: '#ef4444' }}>
                    {maintenanceError}{' '}
                    <button className="hm-btn-secondary" onClick={fetchMaintenance} style={{ marginLeft: '10px', fontSize: '12px' }}>
                      Retry
                    </button>
                  </div>
                )}

                {!maintenanceLoading && !maintenanceError && tasks.length === 0 && (
                  <div className="hm-maint-empty">
                    <div style={{ fontSize: '28px', marginBottom: '8px' }}>🔧</div>
                    <p style={{ margin: '0 0 12px', color: '#64748b', fontSize: '14px' }}>
                      No maintenance tasks scheduled. Click &ldquo;+ Add Task&rdquo; to create one.
                    </p>
                  </div>
                )}

                {!maintenanceLoading && !maintenanceError && tasks.length > 0 && groupedMaintenance.length === 0 && (
                  <div className="hm-maint-empty">
                    <p style={{ margin: '0 0 12px', color: '#64748b', fontSize: '14px' }}>
                      No maintenance tasks match your current search or filter.
                    </p>
                    <button
                      type="button"
                      className="hm-btn-secondary"
                      onClick={() => {
                        setMaintSearch('');
                        setMaintStatusFilter('all');
                      }}
                    >
                      Clear Filters
                    </button>
                  </div>
                )}

                {!maintenanceLoading && groupedMaintenance.length > 0 && (
                  <div className="hm-maint-groups">
                    {groupedMaintenance.map((group) => {
                      const isCollapsed = Boolean(collapsedAssetGroups[group.key]);
                      const assetObj = group.assetObj;
                      const ownershipLabel = assetObj
                        ? assetObj.ownershipType === 'shared'
                          ? 'Shared Family Asset'
                          : `Personal • ${assetObj.owner}`
                        : assetsLoading
                          ? 'Loading asset details...'
                          : 'Household Asset';

                      return (
                        <section className="hm-maint-group" key={group.key}>
                          <div className="hm-maint-group-header">
                            <button
                              type="button"
                              className="hm-maint-group-toggle"
                              aria-expanded={!isCollapsed}
                              onClick={() => toggleAssetGroup(group.key)}
                            >
                              <span className="hm-maint-group-chevron" aria-hidden="true">
                                {isCollapsed ? '▸' : '▾'}
                              </span>
                              <div className="hm-table-thumb" aria-hidden="true">
                                {assetObj?.icon || '📦'}
                              </div>
                              <div className="hm-maint-group-meta">
                                <div className="hm-maint-group-title-row">
                                  <h3 className="hm-maint-group-title">{group.assetName}</h3>
                                  {assetObj?.category && (
                                    <span className="hm-badge-pill hm-maint-cat-pill">
                                      {assetObj.category}
                                    </span>
                                  )}
                                  <span
                                    className={`hm-badge-pill ${assetObj?.ownershipType === 'shared'
                                      ? 'hm-badge-green'
                                      : 'hm-maint-owner-pill'
                                      }`}
                                  >
                                    {ownershipLabel}
                                  </span>
                                </div>
                                <div className="hm-maint-group-counts">
                                  <span>{group.tasks.length} {group.tasks.length === 1 ? 'task' : 'tasks'}</span>
                                  <span>•</span>
                                  <span>{group.activeCount} active</span>
                                  <span>•</span>
                                  <span>{group.completedCount} completed</span>
                                  {group.overdueCount > 0 && (
                                    <>
                                      <span>•</span>
                                      <span className="hm-maint-overdue-count">
                                        {group.overdueCount} overdue
                                      </span>
                                    </>
                                  )}
                                </div>
                              </div>
                            </button>

                            <div className="hm-maint-group-actions">
                              {group.canAddTask && (
                                <button
                                  type="button"
                                  className="hm-btn-secondary hm-maint-group-add-btn"
                                  onClick={() => openAddMaintenanceModal(group.assetId)}
                                >
                                  + Add Task
                                </button>
                              )}
                            </div>
                          </div>

                          {!isCollapsed && (
                            <div className="hm-maint-task-list">
                              {group.tasks.map((task) => {
                                const { canManage, canDelete, isPersonalOther } =
                                  getMaintenanceTaskPermissions(task);
                                const hasCost =
                                  task.cost !== '' &&
                                  task.cost !== null &&
                                  task.cost !== undefined &&
                                  !Number.isNaN(Number(task.cost));

                                return (
                                  <div className="hm-maint-task-row" key={task.id}>
                                    <div className="hm-maint-task-main">
                                      <button
                                        type="button"
                                        role="checkbox"
                                        aria-checked={task.rawStatus === 'completed'}
                                        aria-label={
                                          canManage
                                            ? `Mark task ${task.title} as ${task.rawStatus === 'completed' ? 'pending' : 'completed'
                                            }`
                                            : `Task ${task.title} can only be updated by the personal asset owner`
                                        }
                                        className={`hm-task-checkbox ${task.rawStatus === 'completed' ? 'checked' : ''
                                          }`}
                                        disabled={!canManage}
                                        style={
                                          !canManage
                                            ? { opacity: 0.45, cursor: 'not-allowed' }
                                            : undefined
                                        }
                                        title={
                                          isPersonalOther
                                            ? 'Only the personal asset owner can update this task'
                                            : undefined
                                        }
                                        onClick={() => {
                                          if (canManage) handleUpdateMaintenanceStatus(task);
                                        }}
                                      >
                                        {task.rawStatus === 'completed' ? '✓' : ''}
                                      </button>

                                      <div className="hm-maint-task-info">
                                        <div
                                          className={`hm-maint-task-title ${task.rawStatus === 'completed' ? 'is-completed' : ''
                                            }`}
                                        >
                                          {task.title}
                                        </div>
                                        <div className="hm-maint-task-sub">
                                          <span className={task.isOverdue ? 'hm-maint-due-overdue' : ''}>
                                            Due: {task.due}
                                          </span>
                                          {hasCost && (
                                            <span>
                                              {' '}• Cost: ₹{Number(task.cost).toLocaleString('en-IN')}
                                            </span>
                                          )}
                                        </div>
                                        {task.description && (
                                          <div className="hm-maint-task-desc">{task.description}</div>
                                        )}
                                      </div>
                                    </div>

                                    <div className="hm-maint-task-actions">
                                      {task.isOverdue && (
                                        <span className="hm-badge-pill hm-badge-red">Overdue</span>
                                      )}
                                      <span
                                        className={`hm-badge-pill ${task.rawStatus === 'completed'
                                          ? 'hm-badge-green'
                                          : task.rawStatus === 'in_progress'
                                            ? 'hm-badge-blue'
                                            : 'hm-badge-amber'
                                          }`}
                                      >
                                        {task.status}
                                      </span>
                                      {canManage && (
                                        <button
                                          type="button"
                                          className="hm-btn-secondary hm-maint-action-btn"
                                          onClick={() => startEditingMaintenance(task)}
                                        >
                                          Edit
                                        </button>
                                      )}
                                      {canDelete && (
                                        <button
                                          type="button"
                                          className="hm-btn-secondary hm-maint-action-btn hm-maint-delete-btn"
                                          onClick={() => handleDeleteMaintenance(task.id)}
                                        >
                                          Delete
                                        </button>
                                      )}
                                      {isPersonalOther && (
                                        <span className="hm-maint-owner-only">Owner only</span>
                                      )}
                                    </div>
                                  </div>
                                );
                              })}
                            </div>
                          )}
                        </section>
                      );
                    })}
                  </div>
                )}
              </div>
            ) : page === 'Expenses' ? (
              /* EXPENSES SUBPAGE */
              <div className="hm-subpage-card">
                <div className="hm-page-title-row hm-exp-header">
                  <div>
                    <h2>Household Expense Ledger</h2>
                    <p style={{ margin: '4px 0 0', color: '#8b95a5', fontSize: '13px' }}>
                      Track shared bills, utilities, repairs, groceries, and member contributions.
                    </p>
                  </div>
                  <button
                    type="button"
                    className="hm-btn-primary hm-exp-header-btn"
                    onClick={() => setShowAddExpense(true)}
                  >
                    + Add Expense
                  </button>
                </div>

                {/* Summary Cards */}
                <div className="hm-exp-summary-grid">
                  <div className="hm-exp-summary-card hm-exp-summary-dark">
                    <span className="hm-exp-summary-label">Total Spend</span>
                    <strong className="hm-exp-summary-value">
                      {formatExpenseCurrency(expenseSummary.totalAmount)}
                    </strong>
                    <span className="hm-exp-summary-sub">
                      {expenseSummary.totalCount}{' '}
                      {expenseSummary.totalCount === 1 ? 'Record' : 'Records'} Logged
                    </span>
                  </div>

                  <div className="hm-exp-summary-card hm-exp-summary-emerald">
                    <span className="hm-exp-summary-label">This Month</span>
                    <strong className="hm-exp-summary-value">
                      {formatExpenseCurrency(expenseSummary.monthAmount)}
                    </strong>
                    <span className="hm-exp-summary-sub">
                      {expenseSummary.monthCount}{' '}
                      {expenseSummary.monthCount === 1 ? 'record' : 'records'} in{' '}
                      {expenseSummary.monthLabel}
                    </span>
                  </div>

                  <div className="hm-exp-summary-card hm-exp-summary-amber">
                    <span className="hm-exp-summary-label">Top Category</span>
                    <strong className="hm-exp-summary-value hm-exp-summary-cat">
                      {expenseSummary.topCategoryKey ? (
                        <>
                          <span>{EXPENSE_CATEGORY_META[expenseSummary.topCategoryKey].icon}</span>
                          <span>{EXPENSE_CATEGORY_META[expenseSummary.topCategoryKey].label}</span>
                        </>
                      ) : (
                        '—'
                      )}
                    </strong>
                    <span className="hm-exp-summary-sub">
                      {expenseSummary.topCategoryKey
                        ? `${formatExpenseCurrency(expenseSummary.topCategoryAmount)} total`
                        : 'No spending recorded'}
                    </span>
                  </div>

                  <div className="hm-exp-summary-card hm-exp-summary-blue">
                    <span className="hm-exp-summary-label">
                      {isExpenseFilterActive ? 'Filtered Spending' : 'Average Spend'}
                    </span>
                    <strong className="hm-exp-summary-value">
                      {isExpenseFilterActive
                        ? formatExpenseCurrency(filteredExpensesTotal)
                        : formatExpenseCurrency(expenseSummary.averageAmount)}
                    </strong>
                    <span className="hm-exp-summary-sub">
                      {isExpenseFilterActive
                        ? `${filteredExpenses.length} of ${expenseSummary.totalCount} ${expenseSummary.totalCount === 1 ? 'record' : 'records'
                        }`
                        : expenseSummary.totalCount > 0
                          ? `Across ${expenseSummary.totalCount} ${expenseSummary.totalCount === 1 ? 'entry' : 'entries'
                          }`
                          : 'No entries yet'}
                    </span>
                  </div>
                </div>

                {/* Search, Payer, Sort & Category Controls */}
                <div className="hm-exp-controls">
                  <div className="hm-exp-controls-top">
                    <div className="hm-search-bar hm-exp-search">
                      <Icons.Search />
                      <input
                        id="expense-search-input"
                        name="expenseSearch"
                        aria-label="Search expenses by title, description, or payer"
                        value={expenseSearch}
                        onChange={(e) => setExpenseSearch(e.target.value)}
                        placeholder="Search by title, notes, or payer..."
                      />
                    </div>

                    <div className="hm-exp-selects">
                      <select
                        id="expense-payer-filter"
                        name="expensePayerFilter"
                        aria-label="Filter expenses by payer"
                        className="hm-filter-select hm-exp-select"
                        value={expensePayerFilter}
                        onChange={(e) => setExpensePayerFilter(e.target.value)}
                      >
                        <option value="all">All Members</option>
                        {expensePayerOptions.map((option) => (
                          <option key={option.value} value={option.value}>
                            {option.label}
                          </option>
                        ))}
                      </select>

                      <select
                        id="expense-sort-select"
                        name="expenseSort"
                        aria-label="Sort expenses"
                        className="hm-filter-select hm-exp-select"
                        value={expenseSort}
                        onChange={(e) => setExpenseSort(e.target.value)}
                      >
                        <option value="newest">Newest First</option>
                        <option value="oldest">Oldest First</option>
                        <option value="highest">Highest Amount</option>
                        <option value="lowest">Lowest Amount</option>
                      </select>

                      {hasAnyExpenseControlsActive && (
                        <button
                          type="button"
                          className="hm-btn-secondary hm-exp-clear-btn"
                          onClick={() => {
                            setExpenseSearch('');
                            setExpenseCategoryFilter('all');
                            setExpensePayerFilter('all');
                            setExpenseSort('newest');
                          }}
                        >
                          Clear Filters
                        </button>
                      )}
                    </div>
                  </div>

                  <div
                    className="hm-exp-filter-pills"
                    role="group"
                    aria-label="Filter expenses by category"
                  >
                    {[
                      { id: 'all', label: `All (${expenseSummary.categoryCounts.all})` },
                      {
                        id: 'utilities',
                        label: `⚡ Utilities (${expenseSummary.categoryCounts.utilities})`,
                      },
                      {
                        id: 'groceries',
                        label: `🛒 Groceries (${expenseSummary.categoryCounts.groceries})`,
                      },
                      {
                        id: 'maintenance',
                        label: `🔧 Maintenance (${expenseSummary.categoryCounts.maintenance})`,
                      },
                      {
                        id: 'repairs',
                        label: `🛠️ Repairs (${expenseSummary.categoryCounts.repairs})`,
                      },
                      {
                        id: 'furniture',
                        label: `🛋️ Furniture (${expenseSummary.categoryCounts.furniture})`,
                      },
                      {
                        id: 'other',
                        label: `📦 Other (${expenseSummary.categoryCounts.other})`,
                      },
                    ].map((catItem) => (
                      <button
                        key={catItem.id}
                        type="button"
                        className={`hm-exp-filter-pill ${expenseCategoryFilter === catItem.id ? 'active' : ''
                          }`}
                        onClick={() => setExpenseCategoryFilter(catItem.id)}
                      >
                        {catItem.label}
                      </button>
                    ))}
                  </div>
                </div>

                {expensesLoading && (
                  <div className="hm-exp-empty" style={{ color: '#64748b' }}>
                    Loading expenses...
                  </div>
                )}

                {!expensesLoading && expensesError && (
                  <div className="hm-exp-empty hm-exp-error-box">
                    <p style={{ margin: '0 0 12px', color: '#ef4444', fontWeight: 600 }}>
                      {expensesError}
                    </p>
                    <button type="button" className="hm-btn-secondary" onClick={fetchExpenses}>
                      Retry
                    </button>
                  </div>
                )}

                {!expensesLoading && !expensesError && expenses.length === 0 && (
                  <div className="hm-exp-empty">
                    <div style={{ fontSize: '28px', marginBottom: '8px' }}>🧾</div>
                    <p style={{ margin: '0 0 12px', color: '#64748b', fontSize: '14px' }}>
                      No expenses logged yet. Click &ldquo;+ Add Expense&rdquo; to record household spending.
                    </p>
                  </div>
                )}

                {!expensesLoading &&
                  !expensesError &&
                  expenses.length > 0 &&
                  filteredExpenses.length === 0 && (
                    <div className="hm-exp-empty">
                      <p style={{ margin: '0 0 12px', color: '#64748b', fontSize: '14px' }}>
                        No expenses match your current search or filters.
                      </p>
                      <button
                        type="button"
                        className="hm-btn-secondary"
                        onClick={() => {
                          setExpenseSearch('');
                          setExpenseCategoryFilter('all');
                          setExpensePayerFilter('all');
                          setExpenseSort('newest');
                        }}
                      >
                        Clear Filters
                      </button>
                    </div>
                  )}

                {!expensesLoading && !expensesError && filteredExpenses.length > 0 && (
                  <>
                    {/* Desktop & Tablet Table View */}
                    <div className="hm-table-wrap hm-exp-table-wrap">
                      <table className="hm-clean-table hm-exp-table">
                        <thead>
                          <tr>
                            <th>TITLE</th>
                            <th>CATEGORY</th>
                            <th>DATE</th>
                            <th>DESCRIPTION</th>
                            <th>PAID BY</th>
                            <th className="hm-exp-amount-col">AMOUNT</th>
                            <th style={{ textAlign: 'right' }}>ACTION</th>
                          </tr>
                        </thead>
                        <tbody>
                          {filteredExpenses.map((expense) => {
                            const rawCat = (expense.category || 'other').toLowerCase();
                            const catMeta = EXPENSE_CATEGORY_META[rawCat] || EXPENSE_CATEGORY_META.other;
                            const isCurrentUserPayer =
                              expense.paid_by != null && expense.paid_by === currentUser?.id;
                            const canEditExpense = Boolean(
                              currentUser?.is_family_admin || isCurrentUserPayer
                            );
                            const canDeleteExpense = Boolean(currentUser?.is_family_admin);

                            return (
                              <tr key={expense.id}>
                                <td className="hm-exp-title-cell">
                                  <strong>{expense.title || 'Home expense'}</strong>
                                </td>
                                <td className="hm-exp-nowrap-cell">
                                  <span className={`hm-badge-pill hm-exp-cat-pill ${catMeta.className}`}>
                                    <span aria-hidden="true">{catMeta.icon}</span>
                                    <span>{catMeta.label}</span>
                                  </span>
                                </td>
                                <td className="hm-exp-date-cell">
                                  {formatExpenseDateDisplay(expense.expense_date)}
                                </td>
                                <td className="hm-exp-desc-cell">
                                  {expense.description || '—'}
                                </td>
                                <td className="hm-exp-nowrap-cell">
                                  <span className="hm-badge-pill hm-exp-payer-pill">
                                    <span>{expense.paid_by_name || 'Unknown'}</span>
                                    {isCurrentUserPayer && (
                                      <span className="hm-exp-you-tag">You</span>
                                    )}
                                  </span>
                                </td>
                                <td className="hm-table-price hm-exp-amount-cell">
                                  {formatExpenseCurrency(expense.amount)}
                                </td>
                                <td className="hm-exp-actions-cell">
                                  {canEditExpense && (
                                    <button
                                      type="button"
                                      className="hm-btn-secondary hm-exp-action-btn"
                                      style={{
                                        marginRight: canDeleteExpense ? '6px' : '0',
                                      }}
                                      onClick={() => handleEditExpense(expense)}
                                    >
                                      Edit
                                    </button>
                                  )}
                                  {canDeleteExpense && (
                                    <button
                                      type="button"
                                      className="hm-btn-secondary hm-exp-action-btn hm-exp-delete-btn"
                                      onClick={() => handleDeleteExpense(expense.id)}
                                    >
                                      Delete
                                    </button>
                                  )}
                                  {!canEditExpense && !canDeleteExpense && (
                                    <span className="hm-exp-view-only">View only</span>
                                  )}
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>

                    {/* Mobile Stacked Card View (<= 767px) */}
                    <div className="hm-exp-mobile-list">
                      {filteredExpenses.map((expense) => {
                        const rawCat = (expense.category || 'other').toLowerCase();
                        const catMeta = EXPENSE_CATEGORY_META[rawCat] || EXPENSE_CATEGORY_META.other;
                        const isCurrentUserPayer =
                          expense.paid_by != null && expense.paid_by === currentUser?.id;
                        const canEditExpense = Boolean(
                          currentUser?.is_family_admin || isCurrentUserPayer
                        );
                        const canDeleteExpense = Boolean(currentUser?.is_family_admin);

                        return (
                          <article className="hm-exp-mobile-card" key={expense.id}>
                            <div className="hm-exp-mobile-top">
                              <h3 className="hm-exp-mobile-title">
                                {expense.title || 'Home expense'}
                              </h3>
                              <strong className="hm-exp-mobile-amount">
                                {formatExpenseCurrency(expense.amount)}
                              </strong>
                            </div>

                            <div className="hm-exp-mobile-badges">
                              <span className={`hm-badge-pill hm-exp-cat-pill ${catMeta.className}`}>
                                <span aria-hidden="true">{catMeta.icon}</span>
                                <span>{catMeta.label}</span>
                              </span>
                              <span className="hm-badge-pill hm-exp-payer-pill">
                                <span>{expense.paid_by_name || 'Unknown'}</span>
                                {isCurrentUserPayer && <span className="hm-exp-you-tag">You</span>}
                              </span>
                            </div>

                            <div className="hm-exp-mobile-meta">
                              <span>Date: {formatExpenseDateDisplay(expense.expense_date)}</span>
                            </div>

                            {expense.description && (
                              <p className="hm-exp-mobile-desc">{expense.description}</p>
                            )}

                            <div className="hm-exp-mobile-actions">
                              {canEditExpense && (
                                <button
                                  type="button"
                                  className="hm-btn-secondary hm-exp-action-btn"
                                  onClick={() => handleEditExpense(expense)}
                                >
                                  Edit
                                </button>
                              )}
                              {canDeleteExpense && (
                                <button
                                  type="button"
                                  className="hm-btn-secondary hm-exp-action-btn hm-exp-delete-btn"
                                  onClick={() => handleDeleteExpense(expense.id)}
                                >
                                  Delete
                                </button>
                              )}
                              {!canEditExpense && !canDeleteExpense && (
                                <span className="hm-exp-view-only">View only</span>
                              )}
                            </div>
                          </article>
                        );
                      })}
                    </div>
                  </>
                )}
              </div>
            ) : page === 'Warranties' ? (
              /* WARRANTIES SUBPAGE */
              <div className="hm-subpage-card">
                <div className="hm-page-title-row">
                  <div>
                    <h2>Warranty Management</h2>
                    <p style={{ margin: '4px 0 0', color: '#8b95a5', fontSize: '13px' }}>
                      Monitor appliance and gadget guarantees before they expire.
                    </p>
                  </div>
                </div>

                {assetsLoading && (
                  <div
                    role="status"
                    aria-live="polite"
                    style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}
                  >
                    Loading warranty information...
                  </div>
                )}

                {!assetsLoading && assetsError && (
                  <div
                    role="alert"
                    style={{ textAlign: 'center', padding: '24px', color: '#ef4444' }}
                  >
                    <p style={{ margin: '0 0 12px', fontWeight: 600 }}>
                      {assetsError}
                    </p>
                    <button type="button" className="hm-btn-secondary" onClick={fetchAssets}>
                      Retry
                    </button>
                  </div>
                )}

                {!assetsLoading && !assetsError && assets.length > 0 && (
                  <div className="hm-warr-controls">
                    <div className="hm-warr-controls-top">
                      <div className="hm-search-bar hm-warr-search">
                        <Icons.Search />
                        <input
                          id="warranty-search-input"
                          name="warrantySearch"
                          aria-label="Search warranties by product name or brand"
                          value={warrantySearch}
                          onChange={(e) => setWarrantySearch(e.target.value)}
                          placeholder="Search by product or brand..."
                        />
                      </div>

                      <div className="hm-warr-controls-meta">
                        <span className="hm-warr-result-count">
                          Showing {warrantyPageData.filteredRows.length} of {assets.length}{' '}
                          {assets.length === 1 ? 'asset' : 'assets'}
                        </span>
                        {warrantyPageData.hasActiveFilters && (
                          <button
                            type="button"
                            className="hm-btn-secondary hm-warr-clear-btn"
                            onClick={resetWarrantyFilters}
                          >
                            Clear Filters
                          </button>
                        )}
                      </div>
                    </div>

                    <div
                      className="hm-warr-filter-pills"
                      role="group"
                      aria-label="Filter warranties by status"
                    >
                      {[
                        { id: 'all', label: `All (${warrantyPageData.counts.all})` },
                        { id: 'active', label: `Active (${warrantyPageData.counts.active})` },
                        { id: 'expiring_soon', label: `Expiring Soon (${warrantyPageData.counts.expiring_soon})` },
                        { id: 'expired', label: `Expired (${warrantyPageData.counts.expired})` },
                        { id: 'no_date', label: `No Date Added (${warrantyPageData.counts.no_date})` },
                      ].map((filterItem) => {
                        const isActive = warrantyStatusFilter === filterItem.id;
                        return (
                          <button
                            key={filterItem.id}
                            type="button"
                            aria-pressed={isActive}
                            className={`hm-warr-filter-pill ${isActive ? 'active' : ''}`}
                            onClick={() => updateWarrantyFilter(filterItem.id)}
                          >
                            {filterItem.label}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}

                {!assetsLoading && !assetsError && assets.length === 0 && (
                  <div className="hm-table-wrap">
                    <table className="hm-clean-table">
                      <thead>
                        <tr>
                          <th>PRODUCT</th>
                          <th>BRAND</th>
                          <th>EXPIRATION DATE</th>
                          <th>DAYS REMAINING</th>
                          <th>STATUS</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          <td colSpan="5" style={{ textAlign: 'center', padding: '30px', color: '#94a3b8' }}>
                            No assets tracked yet. Add assets to monitor warranty expiration dates.
                          </td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                )}

                {!assetsLoading &&
                  !assetsError &&
                  assets.length > 0 &&
                  warrantyPageData.filteredRows.length === 0 && (
                    <div className="hm-warr-empty">
                      <p style={{ margin: '0 0 12px', color: '#64748b', fontSize: '14px' }}>
                        No warranties match your current search or filter.
                      </p>
                      <button
                        type="button"
                        className="hm-btn-secondary"
                        onClick={resetWarrantyFilters}
                      >
                        Clear Filters
                      </button>
                    </div>
                  )}

                {!assetsLoading && !assetsError && warrantyPageData.filteredRows.length > 0 && (
                  <div className="hm-table-wrap">
                    <table className="hm-clean-table">
                      <thead>
                        <tr>
                          <th>PRODUCT</th>
                          <th>BRAND</th>
                          <th>EXPIRATION DATE</th>
                          <th>DAYS REMAINING</th>
                          <th>STATUS</th>
                        </tr>
                      </thead>
                      <tbody>
                        {warrantyPageData.filteredRows.map(
                          ({ asset, diffDays, statusText, statusClass }) => (
                            <tr key={asset.id}>
                              <td>
                                <div className="hm-table-item-cell">
                                  <div className="hm-table-thumb">{asset.icon}</div>
                                  <strong>{asset.name}</strong>
                                </div>
                              </td>
                              <td>{asset.brand || 'Unspecified'}</td>
                              <td>{asset.warranty}</td>
                              <td>
                                {diffDays !== null
                                  ? diffDays < 0
                                    ? `${Math.abs(diffDays)} days ago`
                                    : `${diffDays} days`
                                  : '—'}
                              </td>
                              <td>
                                <span className={`hm-badge-pill ${statusClass}`}>{statusText}</span>
                              </td>
                            </tr>
                          )
                        )}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            ) : page === 'Notifications' ? (
              /* NOTIFICATIONS SUBPAGE */
              <div className="hm-subpage-card">
                <div className="hm-page-title-row">
                  <div>
                    <h2>Notification Center</h2>
                    <p style={{ margin: '4px 0 0', color: '#8b95a5', fontSize: '13px' }}>
                      Automated alerts for maintenance deadlines and warranties.
                    </p>
                  </div>
                </div>

                {notificationsLoading && (
                  <div style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}>
                    Loading notifications...
                  </div>
                )}

                {notificationsError && (
                  <div style={{ textAlign: 'center', padding: '20px', color: '#ef4444' }}>
                    {notificationsError}{' '}
                    <button className="hm-btn-secondary" onClick={fetchNotifications} style={{ marginLeft: '10px', fontSize: '12px' }}>
                      Retry
                    </button>
                  </div>
                )}

                {!notificationsLoading && (
                  <div>
                    {notifications.map((n) => (
                      <div
                        key={n.id}
                        className="hm-notification-item"
                        style={{
                          background: n.is_read ? '#ffffff' : '#f0fdf4',
                        }}
                      >
                        <div className="hm-notification-content">
                          <strong style={{ fontSize: '14px', color: '#0f172a' }}>{n.title}</strong>
                          <p style={{ margin: '3px 0 0', fontSize: '12.5px', color: '#64748b' }}>{n.message}</p>
                        </div>

                        <div className="hm-notification-action">
                          {!n.is_read ? (
                            <button
                              className="hm-btn-secondary"
                              style={{ padding: '5px 12px', fontSize: '11px' }}
                              onClick={() => markNotificationAsRead(n.id)}
                            >
                              Mark as Read
                            </button>
                          ) : (
                            <span style={{ fontSize: '11px', color: '#16a34a', fontWeight: 'bold' }}>✓ Read</span>
                          )}
                        </div>
                      </div>
                    ))}
                    {notifications.length === 0 && (
                      <p style={{ textAlign: 'center', color: '#8b95a5', padding: '40px 0' }}>
                        No notifications at this time.
                      </p>
                    )}
                  </div>
                )}
              </div>
            ) : null}
          </div>
        </main>
      </div>

      {/* POPUP MODAL: ADD ASSET */}
      {showAdd && (
        <div className="hm-modal-backdrop" onClick={closeAddAssetModal}>
          <div className="hm-modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 className="hm-modal-title">Add New Family Asset</h3>
            <form onSubmit={addSampleAsset}>
              <div className="hm-form-group">
                <label htmlFor="add-asset-name">Asset Name *</label>
                <input
                  id="add-asset-name"
                  name="name"
                  type="text"
                  value={newAsset}
                  onChange={(e) => setNewAsset(e.target.value)}
                  placeholder="e.g. Dell Laptop / Samsung Washing Machine"
                  required
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-asset-category">Category *</label>
                <select
                  id="add-asset-category"
                  name="category"
                  value={newAssetCategory}
                  onChange={(e) => setNewAssetCategory(e.target.value)}
                >
                  <option value="electronics">Electronics</option>
                  <option value="appliances">Home Appliances</option>
                  <option value="furniture">Furniture</option>
                  <option value="vehicles">Vehicles</option>
                  <option value="other">Other</option>
                </select>
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-asset-ownership">Ownership Type</label>
                <select
                  id="add-asset-ownership"
                  name="ownership_type"
                  value={newAssetOwnershipType}
                  onChange={(e) => setNewAssetOwnershipType(e.target.value)}
                >
                  <option value="personal">Personal Asset</option>
                  <option value="shared">Shared Family Asset</option>
                </select>
              </div>

              {newAssetOwnershipType === 'personal' && currentUser?.is_family_admin && (
                <div className="hm-form-group">
                  <label htmlFor="add-asset-owner">Asset Owner</label>
                  <select
                    id="add-asset-owner"
                    name="owner"
                    value={newAssetOwner}
                    onChange={(e) => setNewAssetOwner(e.target.value)}
                  >
                    <option value="">Assign to self ({currentUser?.username})</option>
                    {familyMembers.map((m) => (
                      <option key={m.id} value={m.id}>
                        {`${m.first_name || ''} ${m.last_name || ''}`.trim() || m.username} ({m.family_role || 'member'})
                      </option>
                    ))}
                  </select>
                </div>
              )}

              {/* Purchased By Selector */}
              <div className="hm-form-group">
                <label htmlFor="add-asset-purchased-by">Purchased By</label>
                <select
                  id="add-asset-purchased-by"
                  name="purchased_by"
                  value={newAssetPurchasedBy}
                  onChange={(e) => setNewAssetPurchasedBy(e.target.value)}
                >
                  <option value="">Myself ({currentUser?.username})</option>
                  {familyMembers.map((m) => (
                    <option key={m.id} value={m.id}>
                      {`${m.first_name || ''} ${m.last_name || ''}`.trim() || m.username} ({m.family_role || 'member'})
                    </option>
                  ))}
                </select>
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-asset-brand">Brand</label>
                <input
                  id="add-asset-brand"
                  name="brand"
                  type="text"
                  value={newAssetBrand}
                  onChange={(e) => setNewAssetBrand(e.target.value)}
                  placeholder="e.g. Dell, Sony, Samsung"
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-asset-price">Purchase Price (₹)</label>
                <input
                  id="add-asset-price"
                  name="purchase_price"
                  type="number"
                  step="0.01"
                  value={newAssetPurchasePrice}
                  onChange={(e) => setNewAssetPurchasePrice(e.target.value)}
                  placeholder="e.g. 55000"
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-asset-purchase-date">Purchase Date</label>
                <input
                  id="add-asset-purchase-date"
                  name="purchase_date"
                  type="date"
                  value={newAssetPurchaseDate}
                  onChange={(e) => setNewAssetPurchaseDate(e.target.value)}
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-asset-warranty-expiry">Warranty Expiry Date</label>
                <input
                  id="add-asset-warranty-expiry"
                  name="warranty_expiry"
                  type="date"
                  value={newAssetWarrantyExpiry}
                  onChange={(e) => setNewAssetWarrantyExpiry(e.target.value)}
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-asset-notes">Notes</label>
                <textarea
                  id="add-asset-notes"
                  name="notes"
                  rows={2}
                  value={newAssetNotes}
                  onChange={(e) => setNewAssetNotes(e.target.value)}
                  placeholder="Additional specs, serial number, or invoice location"
                />
              </div>

              <div className="hm-form-actions">
                <button type="button" className="hm-btn-secondary" onClick={closeAddAssetModal}>
                  Cancel
                </button>
                <button type="submit" className="hm-btn-emerald">
                  Save Asset
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* POPUP MODAL: EDIT ASSET */}
      {editingAsset && (
        <div className="hm-modal-backdrop" onClick={() => setEditingAsset(null)}>
          <div className="hm-modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 className="hm-modal-title">Edit Asset: {editingAsset.name}</h3>
            <form onSubmit={handleUpdateAsset}>
              <div className="hm-form-group">
                <label htmlFor="edit-asset-name">Asset Name *</label>
                <input
                  id="edit-asset-name"
                  name="name"
                  type="text"
                  value={editAssetForm.name}
                  onChange={(e) => setEditAssetForm({ ...editAssetForm, name: e.target.value })}
                  required
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-asset-category">Category *</label>
                <select
                  id="edit-asset-category"
                  name="category"
                  value={editAssetForm.category}
                  onChange={(e) => setEditAssetForm({ ...editAssetForm, category: e.target.value })}
                >
                  <option value="electronics">Electronics</option>
                  <option value="appliances">Home Appliances</option>
                  <option value="furniture">Furniture</option>
                  <option value="vehicles">Vehicles</option>
                  <option value="other">Other</option>
                </select>
              </div>

              {currentUser?.is_family_admin &&
                (editingAsset.ownershipType === 'shared' || editingAsset.ownerId === currentUser?.id) && (
                  <div className="hm-form-group">
                    <label htmlFor="edit-asset-ownership">Ownership Type</label>
                    <select
                      id="edit-asset-ownership"
                      name="ownership_type"
                      value={editAssetForm.ownership_type}
                      onChange={(e) =>
                        setEditAssetForm({
                          ...editAssetForm,
                          ownership_type: e.target.value,
                          owner:
                            e.target.value === 'personal' && editingAsset.ownershipType === 'personal'
                              ? String(editingAsset.ownerId || '')
                              : e.target.value === 'shared'
                                ? ''
                                : editAssetForm.owner,
                        })
                      }
                    >
                      <option value="personal">Personal Asset</option>
                      <option value="shared">Shared Family Asset</option>
                    </select>
                  </div>
                )}

              {currentUser?.is_family_admin &&
                editingAsset.ownershipType === 'shared' &&
                editAssetForm.ownership_type === 'personal' && (
                  <div className="hm-form-group">
                    <label htmlFor="edit-asset-owner">Assign New Personal Owner *</label>
                    <select
                      id="edit-asset-owner"
                      name="owner"
                      value={editAssetForm.owner}
                      onChange={(e) => setEditAssetForm({ ...editAssetForm, owner: e.target.value })}
                      required
                    >
                      <option value="">Select owner</option>
                      {familyMembers.map((m) => (
                        <option key={m.id} value={m.id}>
                          {`${m.first_name || ''} ${m.last_name || ''}`.trim() || m.username} ({m.family_role || 'member'})
                        </option>
                      ))}
                    </select>
                  </div>
                )}

              <div className="hm-form-group">
                <label htmlFor="edit-asset-purchased-by">Purchased By</label>
                <select
                  id="edit-asset-purchased-by"
                  name="purchased_by"
                  value={editAssetForm.purchased_by}
                  onChange={(e) => setEditAssetForm({ ...editAssetForm, purchased_by: e.target.value })}
                >
                  <option value="">Unspecified</option>
                  {familyMembers.map((m) => (
                    <option key={m.id} value={m.id}>
                      {`${m.first_name || ''} ${m.last_name || ''}`.trim() || m.username} ({m.family_role || 'member'})
                    </option>
                  ))}
                </select>
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-asset-brand">Brand</label>
                <input
                  id="edit-asset-brand"
                  name="brand"
                  type="text"
                  value={editAssetForm.brand}
                  onChange={(e) => setEditAssetForm({ ...editAssetForm, brand: e.target.value })}
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-asset-price">Purchase Price (₹)</label>
                <input
                  id="edit-asset-price"
                  name="purchase_price"
                  type="number"
                  step="0.01"
                  value={editAssetForm.purchase_price}
                  onChange={(e) => setEditAssetForm({ ...editAssetForm, purchase_price: e.target.value })}
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-asset-purchase-date">Purchase Date</label>
                <input
                  id="edit-asset-purchase-date"
                  name="purchase_date"
                  type="date"
                  value={editAssetForm.purchase_date}
                  onChange={(e) => setEditAssetForm({ ...editAssetForm, purchase_date: e.target.value })}
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-asset-warranty-expiry">Warranty Expiry</label>
                <input
                  id="edit-asset-warranty-expiry"
                  name="warranty_expiry"
                  type="date"
                  value={editAssetForm.warranty_expiry}
                  onChange={(e) => setEditAssetForm({ ...editAssetForm, warranty_expiry: e.target.value })}
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-asset-notes">Notes</label>
                <textarea
                  id="edit-asset-notes"
                  name="notes"
                  rows={2}
                  value={editAssetForm.notes}
                  onChange={(e) => setEditAssetForm({ ...editAssetForm, notes: e.target.value })}
                  placeholder="Additional specs or invoice location"
                />
              </div>

              <div className="hm-form-actions">
                <button type="button" className="hm-btn-secondary" onClick={() => setEditingAsset(null)}>
                  Cancel
                </button>
                <button type="submit" className="hm-btn-primary">
                  Save Changes
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* POPUP MODAL: ADD MAINTENANCE */}
      {showAddMaintenance && (
        <div className="hm-modal-backdrop" onClick={closeAddMaintenanceModal}>
          <div className="hm-modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 className="hm-modal-title">Schedule Maintenance Task</h3>
            <form onSubmit={handleCreateMaintenance}>
              <div className="hm-form-group">
                <label htmlFor="add-maint-asset">Target Asset *</label>
                <select
                  id="add-maint-asset"
                  name="asset"
                  value={maintenanceForm.asset}
                  onChange={(e) => setMaintenanceForm({ ...maintenanceForm, asset: e.target.value })}
                  required
                >
                  <option value="">Choose an asset</option>
                  {manageableMaintenanceAssets.map((asset) => (
                    <option key={asset.id} value={asset.id}>
                      {asset.name} ({asset.category})
                    </option>
                  ))}
                </select>
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-maint-title">Task Title *</label>
                <input
                  id="add-maint-title"
                  name="title"
                  type="text"
                  value={maintenanceForm.title}
                  onChange={(e) => setMaintenanceForm({ ...maintenanceForm, title: e.target.value })}
                  placeholder="e.g. Filter Cleaning / Annual Oil Service"
                  required
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-maint-description">Description</label>
                <textarea
                  id="add-maint-description"
                  name="description"
                  rows={2}
                  value={maintenanceForm.description}
                  onChange={(e) => setMaintenanceForm({ ...maintenanceForm, description: e.target.value })}
                  placeholder="Details of servicing needed"
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-maint-due-date">Due Date *</label>
                <input
                  id="add-maint-due-date"
                  name="due_date"
                  type="date"
                  value={maintenanceForm.due_date}
                  onChange={(e) => setMaintenanceForm({ ...maintenanceForm, due_date: e.target.value })}
                  required
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-maint-cost">Estimated Cost (₹)</label>
                <input
                  id="add-maint-cost"
                  name="cost"
                  type="number"
                  min="0"
                  step="0.01"
                  value={maintenanceForm.cost}
                  aria-invalid={Boolean(maintenanceFormError)}
                  aria-describedby={maintenanceFormError ? 'add-maint-cost-error' : undefined}
                  onChange={(e) => {
                    const nextCost = e.target.value;
                    setMaintenanceForm({ ...maintenanceForm, cost: nextCost });
                    const { valid } = parseValidatedMaintenanceCost(nextCost);
                    if (!valid) {
                      setMaintenanceFormError(NEGATIVE_MAINTENANCE_COST_MESSAGE);
                    } else if (maintenanceFormError) {
                      setMaintenanceFormError('');
                    }
                  }}
                  placeholder="e.g. 1500"
                />
                {maintenanceFormError && (
                  <p
                    id="add-maint-cost-error"
                    role="alert"
                    style={{
                      margin: '6px 0 0',
                      fontSize: '12px',
                      fontWeight: 600,
                      color: '#dc2626',
                    }}
                  >
                    {maintenanceFormError}
                  </p>
                )}
              </div>

              <div className="hm-form-actions">
                <button type="button" className="hm-btn-secondary" onClick={closeAddMaintenanceModal}>
                  Cancel
                </button>
                <button type="submit" className="hm-btn-emerald" disabled={maintenanceSaving}>
                  {maintenanceSaving ? 'Saving...' : 'Create Task'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* POPUP MODAL: EDIT MAINTENANCE */}
      {editingMaintenance && (
        <div className="hm-modal-backdrop" onClick={closeEditMaintenanceModal}>
          <div className="hm-modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 className="hm-modal-title">Edit Maintenance Task</h3>
            <form onSubmit={handleUpdateMaintenance}>
              <div className="hm-form-group">
                <label htmlFor="edit-maint-asset">Target Asset *</label>
                <select
                  id="edit-maint-asset"
                  name="asset"
                  value={editMaintenanceForm.asset}
                  onChange={(e) => setEditMaintenanceForm({ ...editMaintenanceForm, asset: e.target.value })}
                  required
                >
                  <option value="">Choose an asset</option>
                  {manageableMaintenanceAssets.map((asset) => (
                    <option key={asset.id} value={asset.id}>
                      {asset.name} ({asset.category})
                    </option>
                  ))}
                </select>
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-maint-title">Task Title *</label>
                <input
                  id="edit-maint-title"
                  name="title"
                  type="text"
                  value={editMaintenanceForm.title}
                  onChange={(e) => setEditMaintenanceForm({ ...editMaintenanceForm, title: e.target.value })}
                  required
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-maint-description">Description</label>
                <textarea
                  id="edit-maint-description"
                  name="description"
                  rows={2}
                  value={editMaintenanceForm.description}
                  onChange={(e) => setEditMaintenanceForm({ ...editMaintenanceForm, description: e.target.value })}
                  placeholder="Details of servicing"
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-maint-due-date">Due Date *</label>
                <input
                  id="edit-maint-due-date"
                  name="due_date"
                  type="date"
                  value={editMaintenanceForm.due_date}
                  onChange={(e) => setEditMaintenanceForm({ ...editMaintenanceForm, due_date: e.target.value })}
                  required
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-maint-status">Status</label>
                <select
                  id="edit-maint-status"
                  name="status"
                  value={editMaintenanceForm.status}
                  onChange={(e) => setEditMaintenanceForm({ ...editMaintenanceForm, status: e.target.value })}
                >
                  <option value="pending">Pending</option>
                  <option value="in_progress">In Progress</option>
                  <option value="completed">Completed</option>
                </select>
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-maint-cost">Estimated Cost (₹)</label>
                <input
                  id="edit-maint-cost"
                  name="cost"
                  type="number"
                  min="0"
                  step="0.01"
                  value={editMaintenanceForm.cost}
                  aria-invalid={Boolean(maintenanceFormError)}
                  aria-describedby={maintenanceFormError ? 'edit-maint-cost-error' : undefined}
                  onChange={(e) => {
                    const nextCost = e.target.value;
                    setEditMaintenanceForm({ ...editMaintenanceForm, cost: nextCost });
                    const { valid } = parseValidatedMaintenanceCost(nextCost);
                    if (!valid) {
                      setMaintenanceFormError(NEGATIVE_MAINTENANCE_COST_MESSAGE);
                    } else if (maintenanceFormError) {
                      setMaintenanceFormError('');
                    }
                  }}
                  placeholder="e.g. 1500"
                />
                {maintenanceFormError && (
                  <p
                    id="edit-maint-cost-error"
                    role="alert"
                    style={{
                      margin: '6px 0 0',
                      fontSize: '12px',
                      fontWeight: 600,
                      color: '#dc2626',
                    }}
                  >
                    {maintenanceFormError}
                  </p>
                )}
              </div>

              <div className="hm-form-actions">
                <button type="button" className="hm-btn-secondary" onClick={closeEditMaintenanceModal}>
                  Cancel
                </button>
                <button type="submit" className="hm-btn-primary" disabled={maintenanceSaving}>
                  {maintenanceSaving ? 'Saving...' : 'Save Changes'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* POPUP MODAL: ADD EXPENSE */}
      {showAddExpense && (
        <div className="hm-modal-backdrop" onClick={closeAddExpenseModal}>
          <div className="hm-modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 className="hm-modal-title">Log Household Expense</h3>
            <form onSubmit={handleAddExpense}>
              <div className="hm-form-group">
                <label htmlFor="add-expense-title">Expense Title *</label>
                <input
                  id="add-expense-title"
                  name="title"
                  type="text"
                  value={newExpense.title}
                  onChange={(e) => setNewExpense({ ...newExpense, title: e.target.value })}
                  placeholder="e.g. Electricity Bill / Appliance Repair"
                  required
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-expense-category">Category</label>
                <select
                  id="add-expense-category"
                  name="category"
                  value={newExpense.category}
                  onChange={(e) => setNewExpense({ ...newExpense, category: e.target.value })}
                >
                  <option value="utilities">Utilities</option>
                  <option value="maintenance">Maintenance</option>
                  <option value="groceries">Groceries</option>
                  <option value="repairs">Repairs</option>
                  <option value="furniture">Furniture</option>
                  <option value="other">Other</option>
                </select>
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-expense-paid-by">Paid By</label>
                <select
                  id="add-expense-paid-by"
                  name="paid_by"
                  value={newExpense.paid_by}
                  onChange={(e) =>
                    setNewExpense({ ...newExpense, paid_by: e.target.value })
                  }
                >
                  <option value="">Logged-in user (default)</option>
                  {familyMembers
                    .filter((member) => member.id !== currentUser?.id)
                    .map((member) => {
                      const fullName = `${member.first_name || ''} ${member.last_name || ''}`.trim();

                      return (
                        <option key={member.id} value={member.id}>
                          {fullName || member.username}
                        </option>
                      );
                    })}
                </select>
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-expense-amount">Amount (₹) *</label>
                <input
                  id="add-expense-amount"
                  name="amount"
                  type="number"
                  min="0.01"
                  step="0.01"
                  value={newExpense.amount}
                  onChange={(e) => setNewExpense({ ...newExpense, amount: e.target.value })}
                  placeholder="e.g. 3500"
                  required
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="add-expense-date">Date *</label>
                <input
                  id="add-expense-date"
                  name="expense_date"
                  type="date"
                  max={todayLocalIso}
                  value={newExpense.expense_date}
                  onChange={(e) => setNewExpense({ ...newExpense, expense_date: e.target.value })}
                  required
                />
              </div>

              {/* Description Field */}
              <div className="hm-form-group">
                <label htmlFor="add-expense-description">Description</label>
                <textarea
                  id="add-expense-description"
                  name="description"
                  rows={2}
                  value={newExpense.description}
                  onChange={(e) => setNewExpense({ ...newExpense, description: e.target.value })}
                  placeholder="Optional notes, invoice or receipt details"
                />
              </div>

              <div className="hm-form-actions">
                <button type="button" className="hm-btn-secondary" onClick={closeAddExpenseModal}>
                  Cancel
                </button>
                <button type="submit" className="hm-btn-emerald" disabled={expenseSaving}>
                  {expenseSaving ? 'Saving...' : 'Save Expense'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {editingExpense && (
        <div
          className="hm-modal-backdrop"
          onClick={() => setEditingExpense(null)}
        >
          <div
            className="hm-modal-card"
            onClick={(e) => e.stopPropagation()}
          >
            <h3 className="hm-modal-title">Edit Household Expense</h3>

            <form onSubmit={handleUpdateExpense}>
              <div className="hm-form-group">
                <label htmlFor="edit-expense-title">Expense Title *</label>
                <input
                  id="edit-expense-title"
                  name="title"
                  type="text"
                  value={editExpenseForm.title}
                  onChange={(e) =>
                    setEditExpenseForm({
                      ...editExpenseForm,
                      title: e.target.value,
                    })
                  }
                  required
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-expense-category">Category</label>
                <select
                  id="edit-expense-category"
                  name="category"
                  value={editExpenseForm.category}
                  onChange={(e) =>
                    setEditExpenseForm({
                      ...editExpenseForm,
                      category: e.target.value,
                    })
                  }
                >
                  <option value="utilities">Utilities</option>
                  <option value="maintenance">Maintenance</option>
                  <option value="groceries">Groceries</option>
                  <option value="repairs">Repairs</option>
                  <option value="furniture">Furniture</option>
                  <option value="other">Other</option>
                </select>
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-expense-paid-by">Paid By</label>
                <select
                  id="edit-expense-paid-by"
                  name="paid_by"
                  value={editExpenseForm.paid_by}
                  onChange={(e) =>
                    setEditExpenseForm({
                      ...editExpenseForm,
                      paid_by: e.target.value,
                    })
                  }
                >
                  <option value="">Logged-in user (default)</option>
                  {familyMembers
                    .filter((member) => member.id !== currentUser?.id)
                    .map((member) => {
                      const fullName = `${member.first_name || ''} ${member.last_name || ''}`.trim();

                      return (
                        <option key={member.id} value={member.id}>
                          {fullName || member.username}
                        </option>
                      );
                    })}
                </select>
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-expense-amount">Amount (₹) *</label>
                <input
                  id="edit-expense-amount"
                  name="amount"
                  type="number"
                  min="0.01"
                  step="0.01"
                  value={editExpenseForm.amount}
                  onChange={(e) =>
                    setEditExpenseForm({
                      ...editExpenseForm,
                      amount: e.target.value,
                    })
                  }
                  required
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-expense-date">Date *</label>
                <input
                  id="edit-expense-date"
                  name="expense_date"
                  type="date"
                  max={todayLocalIso}
                  value={editExpenseForm.expense_date}
                  onChange={(e) =>
                    setEditExpenseForm({
                      ...editExpenseForm,
                      expense_date: e.target.value,
                    })
                  }
                  required
                />
              </div>

              <div className="hm-form-group">
                <label htmlFor="edit-expense-description">Description</label>
                <textarea
                  id="edit-expense-description"
                  name="description"
                  rows={2}
                  value={editExpenseForm.description}
                  onChange={(e) =>
                    setEditExpenseForm({
                      ...editExpenseForm,
                      description: e.target.value,
                    })
                  }
                  placeholder="Optional notes or receipt details"
                />
              </div>

              <div className="hm-form-actions">
                <button
                  type="button"
                  className="hm-btn-secondary"
                  onClick={() => setEditingExpense(null)}
                >
                  Cancel
                </button>

                <button type="submit" className="hm-btn-emerald" disabled={expenseSaving}>
                  {expenseSaving ? 'Saving...' : 'Update Expense'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ToastContainer toasts={toasts} onDismiss={dismissToast} />
      <ConfirmDialog
        dialog={confirmDialog}
        onCancel={closeConfirm}
        onConfirm={handleConfirmProceed}
        isProcessing={confirmProcessing}
      />
    </div>
  );
}

export default App;
