import React, { useState } from 'react';
import './dashboard.css';

const API_BASE_URL =
  process.env.REACT_APP_API_BASE_URL ||
  (process.env.NODE_ENV === 'development'
    ? '/api/v1'
    : 'http://127.0.0.1:8000/api/v1');

const VISITOR_LOG_SOURCE =
  'https://www.travelandtourworld.com/visitor-log.txt';

const ROWS_PER_PAGE = 20;
const ADMIN_USER_ID = 1;

const formatUtcAccessTime = (rawValue) => {
  // Guard against empty values so the table can still render gracefully even if
  // a future backend change omits a timestamp for one row.
  if (!rawValue) {
    return 'N/A';
  }

  // If the backend returns a timezone-aware ISO string, we render it explicitly
  // in UTC so the dashboard stays consistent across browsers and machines.
  if (rawValue.endsWith('Z') || /[+-]\d{2}:\d{2}$/.test(rawValue)) {
    const parsedDate = new Date(rawValue);

    return `${parsedDate.toLocaleString(undefined, {
      timeZone: 'UTC',
      hour12: false,
    })} UTC`;
  }

  return `${rawValue.replace('T', ' ')} UTC`;
};

const buildVisiblePageNumbers = (currentPage, totalPages) => {
  // Keep the pagination compact by showing a small moving window of nearby
  // page numbers instead of rendering dozens of buttons at once.
  const pageNumbers = [];
  const startPage = Math.max(1, currentPage - 1);
  const endPage = Math.min(totalPages, currentPage + 1);

  for (let page = startPage; page <= endPage; page += 1) {
    pageNumbers.push(page);
  }

  return pageNumbers;
};

const extractErrorMessage = (errorPayload) => {
  // FastAPI can return either a plain text `detail` string or a structured list
  // of validation issues. This helper normalizes both shapes into one readable
  // message for the dashboard banner.
  if (!errorPayload) {
    return '';
  }

  if (typeof errorPayload.detail === 'string') {
    return errorPayload.detail;
  }

  if (Array.isArray(errorPayload.detail)) {
    return errorPayload.detail
      .map((issue) => issue.msg || 'Validation error')
      .join(', ');
  }

  if (typeof errorPayload.message === 'string') {
    return errorPayload.message;
  }

  return '';
};

const RefreshIcon = () => (
  <svg
    className="refresh-icon"
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    aria-hidden="true"
  >
    <path
      d="M20 11a8 8 0 0 0-14.9-4H3m0 0V3m0 4h4m-3 6a8 8 0 0 0 14.9 4H21m0 0v4m0-4h-4"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

const SearchIcon = () => (
  <svg
    className="search-toggle-icon"
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    aria-hidden="true"
  >
    <path
      d="M21 21l-4.35-4.35m1.85-5.15a7 7 0 11-14 0 7 7 0 0114 0z"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

const Dashboard = () => {
  // `isLoading` drives button disabled states, the loading row in the table,
  // and the "Last refreshed" helper text.
  const [isLoading, setIsLoading] = useState(false);

  // `hasRefreshed` lets us distinguish the initial empty screen from the
  // "refresh completed but no rows were returned" state.
  const [hasRefreshed, setHasRefreshed] = useState(false);

  // `errorMessage` captures backend or network failures so the user can see a
  // real explanation instead of a blank table.
  const [errorMessage, setErrorMessage] = useState('');

  // `searchMeta` holds dashboard metadata such as the live source and the last
  // refresh timestamp returned by the backend.
  const [searchMeta, setSearchMeta] = useState(null);

  // `results` is the final table payload already prepared by the backend.
  const [results, setResults] = useState([]);

  // `currentPage` drives table pagination so the dashboard only shows 20 rows
  // at a time before moving into the next page of results.
  const [currentPage, setCurrentPage] = useState(1);

  // `selectedBlockRow` stores the exact row the user is trying to block. This
  // is what powers the confirmation modal. When it is `null`, the modal stays
  // closed; when it holds a row object, the modal opens for that specific IP.
  const [selectedBlockRow, setSelectedBlockRow] = useState(null);

  // `blockActionStateByIp` keeps per-row UI feedback for the BLOCK button.
  // The key is the unique IP address from each row, so every row can show its
  // own independent state such as `idle`, `loading`, or `success`.
  const [blockActionStateByIp, setBlockActionStateByIp] = useState({});

  // `tableSearchQuery` powers the compact search tool at the top of the table.
  // The search stays purely client-side and filters the already-loaded rows
  // before pagination is applied.
  const [tableSearchQuery, setTableSearchQuery] = useState('');

  const handleRefresh = async () => {
    // Every refresh starts by moving the UI into a clean loading state.
    setIsLoading(true);
    setErrorMessage('');
    setSearchMeta(null);

    try {
      // The frontend never parses the visitor log itself. It simply asks the
      // backend for the latest processed dashboard rows.
      const response = await fetch(`${API_BASE_URL}/visitor-log/refresh`);

      let data = {};

      try {
        data = await response.json();
      } catch {
        data = {};
      }

      // If the backend reports an error, convert it into a visible UI message.
      if (!response.ok) {
        throw new Error(data.detail || 'Refresh request failed.');
      }

      // Store the prepared table rows and the refresh metadata exactly as the
      // backend returned them.
      setResults(data.results || []);
      setCurrentPage(1);
      setTableSearchQuery('');
      setSearchMeta({
        logSource: data.log_source,
        fetchedAtUtc: data.fetched_at_utc,
        totalUniqueIps: data.total_unique_ips,
      });
    } catch (error) {
      // On failure we clear the rows so the table does not show stale results
      // from an earlier refresh that may no longer match the backend state.
      setResults([]);
      setCurrentPage(1);
      setTableSearchQuery('');
      setSearchMeta(null);

      const normalizedMessage =
        error instanceof TypeError && error.message === 'Failed to fetch'
          ? 'Unable to reach the backend. Make sure FastAPI is running on port 8000 and restart the React app after backend/proxy changes.'
          : error.message ||
            'Unable to reach the backend. Make sure FastAPI is running.';

      setErrorMessage(normalizedMessage);
    } finally {
      // Whether the request succeeded or failed, the UI should leave loading
      // mode and remember that at least one refresh attempt happened.
      setHasRefreshed(true);
      setIsLoading(false);
    }
  };

  const handleExportCsv = () => {
    // Skip export if there is nothing meaningful to export yet.
    if (!results.length) {
      return;
    }

    // Keep the CSV column order aligned with the visible table columns so the
    // exported file is easy to compare with what the user sees on screen.
    const header = [
      'IP Address',
      'Hit Frequency',
      'Status',
      'Access',
      'Geolocation',
      'Entity Type',
      'Access Time',
    ];

    // Convert the current in-memory table rows into a plain CSV matrix.
    const rows = results.map((row) => [
      row.ip_address,
      row.hit_frequency,
      row.status_label,
      row.access_url,
      row.geolocation,
      row.entity_type,
      `${row.access_time_ist} | ${formatUtcAccessTime(row.access_time_utc)}`,
    ]);

    // Build and download the CSV file directly in the browser.
    const csvContent = [header, ...rows]
      .map((row) => row.map((value) => `"${value}"`).join(','))
      .join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');

    link.href = url;
    link.setAttribute('download', 'ipicker-live-visitor-log.csv');
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const buildBlockPayload = (row) => {
    // This helper builds the exact payload shape we will eventually send to the
    // backend API. The row already contains the unique `ip_address`, and we add
    // the admin identifier that will later come from your authentication layer.
    return {
      ip_address: row.ip_address,
      admin_user_id: ADMIN_USER_ID,
    };
  };

  const openBlockModal = (row) => {
    // The click handler receives the full row object from the mapped table row.
    // That means the unique IP from that specific row is captured immediately,
    // and we can show the confirmation modal for the correct IP only.
    setSelectedBlockRow(row);
  };

  const closeBlockModal = () => {
    // Closing the modal simply clears the selected row reference.
    setSelectedBlockRow(null);
  };

  const handleConfirmBlock = async () => {
    // If, for any reason, the modal is open without a selected row, we stop
    // early to avoid trying to process an undefined IP address.
    if (!selectedBlockRow) {
      return;
    }

    // Build the future backend payload from the currently selected row.
    const blockPayload = buildBlockPayload(selectedBlockRow);
    const targetIp = blockPayload.ip_address;

    // Mark only this row as loading. Because the state is keyed by IP address,
    // no other row's button is affected.
    setBlockActionStateByIp((previousState) => ({
      ...previousState,
      [targetIp]: 'loading',
    }));

    // Close the confirmation modal immediately so the table can show the row's
    // loading state without leaving the user stuck in the dialog.
    closeBlockModal();

    try {
      // Clear any previous page-level error before sending the new block
      // request. This keeps old failure messages from hanging around after
      // the user retries a row and the new request succeeds.
      setErrorMessage('');

      // This POST request is the real bridge between the clicked table row and
      // the backend Cloudflare integration. The payload contains the exact
      // row IP plus the acting admin identifier prepared in `buildBlockPayload`.
      const response = await fetch(`${API_BASE_URL}/security/block-ip`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(blockPayload),
      });

      let responseData = {};

      try {
        responseData = await response.json();
      } catch {
        responseData = {};
      }

      if (!response.ok) {
        throw new Error(
          extractErrorMessage(responseData) ||
            'Unable to block the selected IP in Cloudflare.'
        );
      }

      // Keep a small console trace for development so you can confirm that the
      // correct row IP and admin ID were sent and accepted by the backend.
      console.log('Cloudflare block action result:', responseData);

      // Move only the clicked row into a success state.
      setBlockActionStateByIp((previousState) => ({
        ...previousState,
        [targetIp]: 'success',
      }));
    } catch (error) {
      // If a future backend call fails, this branch resets the row back to an
      // idle state so the user can try again.
      setBlockActionStateByIp((previousState) => ({
        ...previousState,
        [targetIp]: 'idle',
      }));

      // Surface the backend error in the existing dashboard feedback area so
      // the user gets an immediate explanation without opening devtools.
      setErrorMessage(
        error.message || 'Unable to block the selected IP in Cloudflare.'
      );

      console.error('BLOCK action failed:', error);
    }
  };

  const getBlockButtonLabel = (ipAddress) => {
    // Read the current UI state for this exact IP row. Because each row is
    // keyed by its unique IP, the label always matches the correct row.
    const actionState = blockActionStateByIp[ipAddress] || 'idle';

    if (actionState === 'loading') {
      return 'Blocking...';
    }

    if (actionState === 'success') {
      return 'Blocked';
    }

    return 'BLOCK';
  };

  const isBlockButtonBusy = (ipAddress) => {
    // Disable the row button while processing or after success so the user does
    // not trigger duplicate actions for the same IP by clicking repeatedly.
    const actionState = blockActionStateByIp[ipAddress] || 'idle';
    return actionState === 'loading' || actionState === 'success';
  };

  const lastRefreshedLabel = searchMeta?.fetchedAtUtc
    ? formatUtcAccessTime(searchMeta.fetchedAtUtc)
    : 'Not refreshed yet';

  // Normalize the search query once so the table filter can compare every field
  // in a case-insensitive way.
  const normalizedTableSearchQuery = tableSearchQuery.trim().toLowerCase();

  // Apply the table-level search before pagination. This allows the search tool
  // to narrow the full live result set, not just the currently visible page.
  const filteredResults = results.filter((row) => {
    if (!normalizedTableSearchQuery) {
      return true;
    }

    return [
      row.ip_address,
      String(row.hit_frequency),
      row.status_label,
      row.access_url,
      row.geolocation,
      row.entity_type,
      row.access_time_ist,
      formatUtcAccessTime(row.access_time_utc),
    ].some((value) =>
      value.toLowerCase().includes(normalizedTableSearchQuery)
    );
  });

  // Derive the current pagination state from the filtered result set.
  const totalPages = Math.max(1, Math.ceil(filteredResults.length / ROWS_PER_PAGE));
  const pageStartIndex = (currentPage - 1) * ROWS_PER_PAGE;
  const pageEndIndex = pageStartIndex + ROWS_PER_PAGE;
  const paginatedResults = filteredResults.slice(pageStartIndex, pageEndIndex);
  const visiblePageNumbers = buildVisiblePageNumbers(currentPage, totalPages);

  const renderPagination = (positionLabel) => {
    // Hide the pagination controls while loading or when there are no results,
    // because there is nothing to paginate in those states.
    if (isLoading || !results.length) {
      return null;
    }

    return (
      <div className="pagination-bar" aria-label={`${positionLabel} pagination`}>
        <span className="pagination-summary">
          Showing {pageStartIndex + 1}-{Math.min(pageEndIndex, filteredResults.length)} of{' '}
          {filteredResults.length}
        </span>

        <div className="pagination-controls">
          <button
            type="button"
            className="pagination-button"
            onClick={() => setCurrentPage((page) => Math.max(1, page - 1))}
            disabled={currentPage === 1}
          >
            Previous
          </button>

          {currentPage > 2 ? (
            <button
              type="button"
              className="pagination-button"
              onClick={() => setCurrentPage(1)}
            >
              1
            </button>
          ) : null}

          {currentPage > 3 ? (
            <span className="pagination-ellipsis" aria-hidden="true">
              ...
            </span>
          ) : null}

          {visiblePageNumbers.map((pageNumber) => (
            <button
              key={pageNumber}
              type="button"
              className={`pagination-button ${pageNumber === currentPage ? 'active' : ''}`}
              onClick={() => setCurrentPage(pageNumber)}
              aria-current={pageNumber === currentPage ? 'page' : undefined}
            >
              {pageNumber}
            </button>
          ))}

          {currentPage < totalPages - 2 ? (
            <span className="pagination-ellipsis" aria-hidden="true">
              ...
            </span>
          ) : null}

          {currentPage < totalPages - 1 ? (
            <button
              type="button"
              className="pagination-button"
              onClick={() => setCurrentPage(totalPages)}
            >
              {totalPages}
            </button>
          ) : null}

          <button
            type="button"
            className="pagination-button"
            onClick={() =>
              setCurrentPage((page) => Math.min(totalPages, page + 1))
            }
            disabled={currentPage === totalPages}
          >
            Next
          </button>
        </div>
      </div>
    );
  };

  return (
    <div className="dashboard-shell">
      <nav className="dashboard-navbar">
        <div className="brand-mark" aria-hidden="true">
          IP
        </div>
        <h1>IPicker</h1>
      </nav>

      <main className="dashboard-main">
        <section className="hero-panel">
          <p className="eyebrow">IP Forensic Engine</p>
          <h2>Monitor the live visitor stream and surface risky actors fast.</h2>
          <p className="hero-copy">
            Refresh directly from the Travel And Tour World visitor log to review
            unique IPs, hit frequency, bot heuristics, geolocation context, and
            the latest access times in UTC and IST.
          </p>
        </section>

        <section className="search-panel">
          <label className="search-label" htmlFor="log-source">
            Live visitor log source
          </label>
          <div className="search-row">
            <div id="log-source" className="log-source-card">
              <span className="log-source-label">Source</span>
              <a
                href={VISITOR_LOG_SOURCE}
                target="_blank"
                rel="noreferrer"
                className="log-source-link"
              >
                {VISITOR_LOG_SOURCE}
              </a>
            </div>
            <button
              type="button"
              className="search-button"
              onClick={handleRefresh}
              disabled={isLoading}
            >
              <RefreshIcon />
              {isLoading ? 'Refreshing...' : 'Refresh'}
            </button>
            <button
              type="button"
              className="export-button"
              onClick={handleExportCsv}
              disabled={isLoading || !results.length}
            >
              Export CSV
            </button>
          </div>

          {errorMessage ? (
            <div className="search-feedback error-feedback" role="alert">
              {errorMessage}
            </div>
          ) : null}

          {searchMeta ? (
            <div className="search-feedback search-summary">
              <span>Log Source: Live visitor stream</span>
              <span>Unique IPs: {searchMeta.totalUniqueIps}</span>
              <span>Fetched At: {formatUtcAccessTime(searchMeta.fetchedAtUtc)}</span>
            </div>
          ) : null}
        </section>

        <section className="table-panel">
          <div className="table-header">
            <div>
              <p className="table-kicker">Investigation Results</p>
              <h3>URL Access Overview</h3>
              <p className="last-refreshed">
                Last refreshed: {isLoading ? 'Refreshing now...' : lastRefreshedLabel}
              </p>
            </div>
            <div className="table-header-actions">
              <label className="table-search" htmlFor="table-search-input">
                <span className="table-search-trigger" aria-hidden="true">
                  <SearchIcon />
                </span>
                <input
                  id="table-search-input"
                  type="text"
                  className="table-search-input"
                  placeholder="Search rows"
                  value={tableSearchQuery}
                  onChange={(event) => {
                    // Reset to page 1 whenever the table search changes so the
                    // user immediately sees the first matching set of rows.
                    setTableSearchQuery(event.target.value);
                    setCurrentPage(1);
                  }}
                />
              </label>

              <span className="result-count">
                {isLoading
                  ? 'Loading results'
                  : `${filteredResults.length} ${
                      filteredResults.length === 1 ? 'result' : 'results'
                    }`}
              </span>
            </div>
          </div>

          {renderPagination('Top')}

          <div className="table-wrapper">
            <table className="results-table">
              <thead>
                <tr>
                  <th>IP Address</th>
                  <th>Hit Frequency</th>
                  <th>Status</th>
                  <th>Access</th>
                  <th>Geolocation</th>
                  <th>Entity Type</th>
                  <th>Access Time</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {isLoading ? (
                  <tr>
                    <td colSpan="8" className="loading-state">
                      <span className="loading-spinner" aria-hidden="true" />
                      Fetching and analyzing the live visitor log...
                    </td>
                  </tr>
                ) : paginatedResults.length > 0 ? (
                  paginatedResults.map((row) => (
                    <tr key={`${row.ip_address}-${row.access_time_utc}`}>
                      <td className="ip-cell">{row.ip_address}</td>
                      <td>{row.hit_frequency}</td>
                      <td>
                        <span
                          className={`risk-badge ${row.status_label
                            .toLowerCase()
                            .replace(/\s+/g, '-')}`}
                        >
                          {row.status_label}
                        </span>
                      </td>
                      <td>
                        <a
                          href={row.access_url}
                          target="_blank"
                          rel="noreferrer"
                          className="access-link"
                        >
                          {row.access_url}
                        </a>
                      </td>
                      <td>{row.geolocation}</td>
                      <td>{row.entity_type}</td>
                      <td>
                        <div className="access-time-stack">
                          <span>{row.access_time_ist}</span>
                          <span>{formatUtcAccessTime(row.access_time_utc)}</span>
                        </div>
                      </td>
                      <td>
                        <button
                          type="button"
                          className={`block-button ${
                            blockActionStateByIp[row.ip_address] || 'idle'
                          }`}
                          onClick={() => openBlockModal(row)}
                          disabled={isBlockButtonBusy(row.ip_address)}
                        >
                          {getBlockButtonLabel(row.ip_address)}
                        </button>
                      </td>
                    </tr>
                  ))
                ) : hasRefreshed ? (
                  <tr>
                    <td colSpan="8" className="empty-state">
                      <strong>No visitor activity found.</strong>
                      <span>
                        Try refreshing again after new visitor log entries arrive.
                      </span>
                    </td>
                  </tr>
                ) : (
                  <tr>
                    <td colSpan="8" className="empty-state">
                      <strong>Run your first refresh.</strong>
                      <span>
                        Use the Refresh button to fetch the latest unique IPs
                        from the live visitor log.
                      </span>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {renderPagination('Bottom')}
        </section>

        {selectedBlockRow ? (
          <div className="modal-overlay" role="presentation">
            <div
              className="confirmation-modal"
              role="dialog"
              aria-modal="true"
              aria-labelledby="block-modal-title"
            >
              <h4 id="block-modal-title">Confirm Block</h4>
              <p>Are you sure you want to block this IP?</p>
              <p className="modal-ip">{selectedBlockRow.ip_address}</p>

              <div className="modal-actions">
                <button
                  type="button"
                  className="modal-button secondary"
                  onClick={closeBlockModal}
                >
                  Cancel
                </button>
                <button
                  type="button"
                  className="modal-button primary"
                  onClick={handleConfirmBlock}
                >
                  Confirm Block
                </button>
              </div>
            </div>
          </div>
        ) : null}
      </main>
    </div>
  );
};

export default Dashboard;
