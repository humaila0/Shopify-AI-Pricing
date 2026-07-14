import { useState, useEffect } from 'react';
import {
  AppProvider,
  Frame,
  Page,
  Tabs,
  Card,
  DataTable,
  Spinner,
  Banner,
  FormLayout,
  TextField,
  Select,
  Button,
  BlockStack,
  EmptyState,
} from '@shopify/polaris';
import '@shopify/polaris/build/esm/styles.css';
import './App.css';

const API_BASE = 'http://127.0.0.1:8000';

function App() {
  const [selectedTab, setSelectedTab] = useState(0);
  const [products, setProducts] = useState([]);
  const [history, setHistory] = useState([]);
  const [settings, setSettings] = useState(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const tabs = [
    { id: 'products', content: 'Products' },
    { id: 'history', content: 'Price History' },
    { id: 'settings', content: 'Settings' },
  ];

  const fetchProducts = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/products`);
      if (!res.ok) throw new Error('Server responded with an error.');
      const data = await res.json();
      setProducts(data);
    } catch (err) {
      setError('Could not reach the backend. Make sure the server is running at ' + API_BASE + '.');
    } finally {
      setLoading(false);
    }
  };

  const fetchHistory = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/price-history`);
      if (!res.ok) throw new Error('Server responded with an error.');
      const data = await res.json();
      setHistory(data);
    } catch (err) {
      setError('Could not reach the backend. Make sure the server is running at ' + API_BASE + '.');
    } finally {
      setLoading(false);
    }
  };

  const fetchSettings = async () => {
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/settings`);
      if (!res.ok) throw new Error('Server responded with an error.');
      const data = await res.json();
      setSettings(data);
    } catch (err) {
      setError('Could not reach the backend. Make sure the server is running at ' + API_BASE + '.');
    }
  };

  useEffect(() => {
    fetchProducts();
    fetchHistory();
    fetchSettings();
  }, []);

  const handleTabChange = (index) => {
    setSelectedTab(index);
    if (index === 0) fetchProducts();
    if (index === 1) fetchHistory();
    if (index === 2) fetchSettings();
  };

  const runNow = async () => {
    setLoading(true);
    setMessage(null);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/pricing/run-now`, { method: 'POST' });
      if (!res.ok) throw new Error('Server responded with an error.');
      const data = await res.json();
      setMessage(`Pricing cycle complete. ${data.updated_count} products updated.`);
      await fetchProducts();
      await fetchHistory();
    } catch (err) {
      setError('Could not reach the backend. Make sure the server is running at ' + API_BASE + '.');
    } finally {
      setLoading(false);
    }
  };

  const saveSettings = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/settings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(settings),
      });
      if (!res.ok) throw new Error('Server responded with an error.');
      setMessage('Settings saved.');
    } catch (err) {
      setError('Could not save settings. Make sure the server is running at ' + API_BASE + '.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppProvider i18n={{}}>
      <Frame>
        <Page
          title="AI Dynamic Pricing Assistant"
          primaryAction={{ content: 'Run pricing now', onAction: runNow, loading }}
        >
          {message && <Banner tone="success" onDismiss={() => setMessage(null)}>{message}</Banner>}
          {error && <Banner tone="critical" onDismiss={() => setError(null)}>{error}</Banner>}

          <Card>
            <Tabs tabs={tabs} selected={selectedTab} onSelect={handleTabChange} />

            {loading && <Spinner accessibilityLabel="Loading" size="large" />}

            {!loading && !error && selectedTab === 0 && (
              products.length === 0 ? (
                <EmptyState heading="No products found" image="">
                  <p>No products were returned from Shopify. Check that your dev store has products and your Admin API token is valid.</p>
                </EmptyState>
              ) : (
                <DataTable
                  columnContentTypes={['text', 'numeric', 'numeric', 'text', 'text']}
                  headings={['Product', 'Inventory', 'Price', 'Vendor', 'Type']}
                  rows={products.map((p) => [
                    p.title,
                    p.inventory,
                    `$${p.price}`,
                    p.vendor,
                    p.product_type,
                  ])}
                />
              )
            )}

            {!loading && !error && selectedTab === 1 && (
              history.length === 0 ? (
                <EmptyState heading="No pricing updates yet" image="">
                  <p>Click "Run pricing now" above to run your first pricing cycle. Any changes will show up here with full AI reasoning and timestamps.</p>
                </EmptyState>
              ) : (
                <DataTable
                  columnContentTypes={['text', 'numeric', 'numeric', 'numeric', 'text', 'text']}
                  headings={['Product', 'Old Price', 'New Price', 'Inventory', 'AI Reason', 'Timestamp']}
                  rows={history.map((h) => [
                    h.product_title,
                    `$${h.old_price}`,
                    `$${h.new_price}`,
                    h.inventory,
                    h.ai_reason,
                    new Date(h.timestamp).toLocaleString(),
                  ])}
                />
              )
            )}

            {!loading && !error && selectedTab === 2 && settings && (
              <Card>
                <BlockStack gap="400">
                  <FormLayout>
                    <TextField
                      label="Inventory Threshold"
                      type="number"
                      value={String(settings.threshold)}
                      onChange={(val) => setSettings({ ...settings, threshold: Number(val) })}
                      helpText="Pricing logic applies when stock is at or below this number"
                    />
                    <TextField
                      label="Max Price Increase (%)"
                      type="number"
                      value={String(settings.max_price_percent)}
                      onChange={(val) => setSettings({ ...settings, max_price_percent: Number(val) })}
                      helpText="AI will never recommend a price above current price + this %"
                    />
                    <Select
                      label="Review Frequency"
                      options={[
                        { label: 'Hourly', value: 'hourly' },
                        { label: 'Daily', value: 'daily' },
                        { label: 'Weekly', value: 'weekly' },
                        { label: 'Monthly', value: 'monthly' },
                      ]}
                      value={settings.review_frequency}
                      onChange={(val) => setSettings({ ...settings, review_frequency: val })}
                    />
                    <TextField
                      label="AI Behavior Prompt (optional)"
                      multiline={3}
                      value={settings.ai_prompt}
                      onChange={(val) => setSettings({ ...settings, ai_prompt: val })}
                      helpText='e.g. "Be aggressive for premium products and conservative for low-cost items."'
                    />
                    <Button variant="primary" onClick={saveSettings} loading={loading}>
                      Save Settings
                    </Button>
                  </FormLayout>
                </BlockStack>
              </Card>
            )}
          </Card>
        </Page>
      </Frame>
    </AppProvider>
  );
}

export default App;