/**
 * Shared utility functions for Smart Bus Dashboard
 * This file provides helper functions for API calls and data processing
 */

const API_BASE = '';

/**
 * Fetch latest data for a specific bus or all buses
 */
async function fetchLatestData(busId = null) {
  try {
    const url = busId 
      ? `${API_BASE}/api/latest?bus_id=${encodeURIComponent(busId)}`
      : `${API_BASE}/api/latest`;
    const response = await fetch(url);
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    console.error('Error fetching latest data:', error);
    throw error;
  }
}

/**
 * Fetch history data
 */
async function fetchHistory(busId = null, limit = 100, offset = 0) {
  try {
    let url = `${API_BASE}/api/history?limit=${limit}&offset=${offset}`;
    if (busId) {
      url += `&bus_id=${encodeURIComponent(busId)}`;
    }
    const response = await fetch(url);
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const data = await response.json();
    return data.data || [];
  } catch (error) {
    console.error('Error fetching history:', error);
    throw error;
  }
}

/**
 * Fetch statistics
 */
async function fetchStats(busId = null) {
  try {
    let url = `${API_BASE}/api/stats`;
    if (busId) {
      url += `?bus_id=${encodeURIComponent(busId)}`;
    }
    const response = await fetch(url);
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    console.error('Error fetching stats:', error);
    throw error;
  }
}

/**
 * Check API health
 */
async function checkHealth() {
  try {
    const response = await fetch(`${API_BASE}/api/health`);
    return response.ok;
  } catch (error) {
    return false;
  }
}

/**
 * Format timestamp to readable format
 */
function formatTimestamp(timestamp) {
  try {
    const date = new Date(timestamp);
    return {
      time: date.toLocaleTimeString('fr-FR'),
      date: date.toLocaleDateString('fr-FR'),
      full: date.toLocaleString('fr-FR')
    };
  } catch (error) {
    return { time: '-', date: '-', full: '-' };
  }
}

/**
 * Calculate occupancy percentage
 */
function calculateOccupancy(count, max) {
  if (!max || max === 0) return 0;
  return Math.round((count / max) * 100);
}

/**
 * Get occupancy status (color class)
 */
function getOccupancyStatus(percentage) {
  if (percentage >= 80) return 'danger';
  if (percentage >= 50) return 'warning';
  return 'success';
}

/**
 * Extract unique bus IDs from history
 */
function extractBusIds(history) {
  return [...new Set(history.map(item => item.bus_id))];
}

/**
 * Group history by bus ID
 */
function groupByBusId(history) {
  const grouped = {};
  history.forEach(item => {
    if (!grouped[item.bus_id]) {
      grouped[item.bus_id] = [];
    }
    grouped[item.bus_id].push(item);
  });
  return grouped;
}

/**
 * Calculate average from array of numbers
 */
function calculateAverage(numbers) {
  const validNumbers = numbers.filter(n => n !== undefined && n !== null && !isNaN(n));
  if (validNumbers.length === 0) return null;
  return validNumbers.reduce((a, b) => a + b, 0) / validNumbers.length;
}

/**
 * Get latest data for each bus
 */
async function getAllBusesLatest() {
  try {
    const history = await fetchHistory(null, 100);
    const busIds = extractBusIds(history);
    const buses = [];
    
    for (const busId of busIds) {
      try {
        const latest = await fetchLatestData(busId);
        buses.push(latest);
      } catch (error) {
        console.warn(`Could not fetch latest data for ${busId}:`, error);
      }
    }
    
    return buses;
  } catch (error) {
    console.error('Error getting all buses latest:', error);
    return [];
  }
}

// Export functions for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    fetchLatestData,
    fetchHistory,
    fetchStats,
    checkHealth,
    formatTimestamp,
    calculateOccupancy,
    getOccupancyStatus,
    extractBusIds,
    groupByBusId,
    calculateAverage,
    getAllBusesLatest
  };
}
