
import { useState, useEffect } from "react";
import axios from "axios";
import "./App.css";

const API_URL = "http://127.0.0.1:8001";

function App() {
  const [phoneNumber, setPhoneNumber] = useState("");
  const [customer, setCustomer] = useState(null);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  // Latest WhatsApp event
  const [whatsappEvent, setWhatsappEvent] = useState(null);

  const [form, setForm] = useState({
    name: "",
    email: "",
    location: "",
    lead_source: "WhatsApp"
  });

  // Fetch latest WhatsApp event every 3 seconds
  useEffect(() => {
    let isMounted = true;

    const fetchWhatsAppEvent = async () => {
      try {
        const response = await axios.get(
          `${API_URL}/latest-whatsapp-event`
        );

        if (isMounted && response.data.event) {
          setWhatsappEvent(response.data.event);
        }
      } catch (error) {
        console.error("WhatsApp event error:", error);
      }
    };

    fetchWhatsAppEvent();

    const interval = setInterval(fetchWhatsAppEvent, 3000);

    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, []);

  // Identify customer manually
  const identifyCustomer = async () => {
    if (!phoneNumber.trim()) {
      alert("Please enter a phone number");
      return;
    }

    setLoading(true);
    setCustomer(null);
    setStatus("");
    setErrorMessage("");

    try {
      const response = await axios.post(
        `${API_URL}/incoming-call`,
        {
          phone_number: phoneNumber.trim()
        }
      );

      setStatus(response.data.status);
      setCustomer(response.data.customer || null);

      if (response.data.status === "new_customer") {
        setForm({
          name: "",
          email: "",
          location: "",
          lead_source: "WhatsApp"
        });
      }
    } catch (error) {
      console.error(error);

      setStatus("error");

      setErrorMessage(
        error.response?.data?.detail ||
        "Unable to connect to the server."
      );
    } finally {
      setLoading(false);
    }
  };

  // Handle registration form changes
  const handleFormChange = (e) => {
    const { name, value } = e.target;

    setForm((previous) => ({
      ...previous,
      [name]: value
    }));
  };

  // Register new customer
  const registerCustomer = async (e) => {
    e.preventDefault();

    if (!form.name.trim() || !form.location.trim()) {
      alert("Please enter customer name and location.");
      return;
    }

    setSaving(true);
    setErrorMessage("");

    try {
      const response = await axios.post(
        `${API_URL}/register-customer`,
        {
          name: form.name.trim(),
          phone_number: phoneNumber.trim(),
          email: form.email.trim() || null,
          location: form.location.trim(),
          lead_source: form.lead_source
        }
      );

      setCustomer(response.data.customer);
      setStatus("existing_customer");
      setErrorMessage("");

      alert("Customer registered successfully!");

    } catch (error) {
      console.error(error);

      setErrorMessage(
        error.response?.data?.detail ||
        "Customer registration failed."
      );
    } finally {
      setSaving(false);
    }
  };

  // Open WhatsApp sender in manual search
  const identifyWhatsAppCustomer = () => {
    if (!whatsappEvent?.phone_number) return;

    setPhoneNumber(whatsappEvent.phone_number);
    setCustomer(whatsappEvent.customer || null);
    setStatus(whatsappEvent.status);

    setErrorMessage("");

    if (whatsappEvent.status === "new_customer") {
      setForm({
        name: "",
        email: "",
        location: "",
        lead_source: "WhatsApp"
      });
    }

    window.scrollTo({
      top: 0,
      behavior: "smooth"
    });
  };

  return (
    <div className="dashboard">

      {/* Header */}
      <header className="header">
        <h1>Caller ID System</h1>
        <span>Employee Dashboard</span>
      </header>

      <main className="content">

        {/* Manual Caller Search */}
        <section className="search-card">
          <h2>Incoming Call Identification</h2>

          <p>
            Enter a caller's phone number to identify the customer.
          </p>

          <div className="search-box">
            <input
              type="tel"
              placeholder="+14075550101"
              value={phoneNumber}
              onChange={(e) => setPhoneNumber(e.target.value)}
            />

            <button
              onClick={identifyCustomer}
              disabled={loading}
            >
              {loading ? "Searching..." : "Identify Caller"}
            </button>
          </div>
        </section>

        {/* WhatsApp Incoming Message */}
        <section className="result-card">

          <h2>WhatsApp Incoming Messages</h2>

          {!whatsappEvent ? (
            <p>
              Waiting for incoming WhatsApp messages...
            </p>
          ) : (
            <div>

              <p>
                <strong>Phone Number:</strong>{" "}
                {whatsappEvent.phone_number}
              </p>

              <p>
                <strong>Message:</strong>{" "}
                {whatsappEvent.message || "No text message"}
              </p>

              <p>
                <strong>Message Type:</strong>{" "}
                {whatsappEvent.message_type}
              </p>

              {whatsappEvent.status === "existing_customer" &&
                whatsappEvent.customer && (
                  <div>
                    <h3>Existing Customer Found</h3>

                    <p>
                      <strong>Customer ID:</strong>{" "}
                      {whatsappEvent.customer.customer_id}
                    </p>

                    <p>
                      <strong>Name:</strong>{" "}
                      {whatsappEvent.customer.name}
                    </p>

                    <p>
                      <strong>Phone:</strong>{" "}
                      {whatsappEvent.customer.phone_number}
                    </p>

                    <p>
                      <strong>Email:</strong>{" "}
                      {whatsappEvent.customer.email || "Not available"}
                    </p>

                    <p>
                      <strong>Location:</strong>{" "}
                      {whatsappEvent.customer.location || "Not available"}
                    </p>

                    <p>
                      <strong>Lead Source:</strong>{" "}
                      {whatsappEvent.customer.lead_source || "Not available"}
                    </p>
                  </div>
                )}

              {whatsappEvent.status === "new_customer" && (
                <div>
                  <h3>New Customer</h3>

                  <p>
                    This WhatsApp number is not registered.
                  </p>
                </div>
              )}

              <button onClick={identifyWhatsAppCustomer}>
                View Customer / Register
              </button>

            </div>
          )}
        </section>

        {/* Existing Customer Profile */}
        {status === "existing_customer" && customer && (
          <section className="result-card existing">

            <h2>Customer Profile</h2>

            <p>
              <strong>Customer ID:</strong> {customer.customer_id}
            </p>

            <p>
              <strong>Name:</strong> {customer.name}
            </p>

            <p>
              <strong>Phone:</strong> {customer.phone_number}
            </p>

            <p>
              <strong>Email:</strong>{" "}
              {customer.email || "Not available"}
            </p>

            <p>
              <strong>Location:</strong>{" "}
              {customer.location || "Not available"}
            </p>

            <p>
              <strong>Lead Source:</strong>{" "}
              {customer.lead_source || "Not available"}
            </p>

          </section>
        )}

        {/* New Customer Registration */}
        {status === "new_customer" && (
          <section className="result-card new">

            <h2>New Customer</h2>

            <p>
              This phone number is not registered.
            </p>

            <h3>Register Customer</h3>

            <form
              onSubmit={registerCustomer}
              className="registration-form"
            >

              <label>Customer Name *</label>

              <input
                type="text"
                name="name"
                placeholder="Enter customer name"
                value={form.name}
                onChange={handleFormChange}
                required
              />

              <label>Phone Number</label>

              <input
                type="tel"
                value={phoneNumber}
                readOnly
              />

              <label>Email</label>

              <input
                type="email"
                name="email"
                placeholder="Enter email address"
                value={form.email}
                onChange={handleFormChange}
              />

              <label>Location *</label>

              <input
                type="text"
                name="location"
                placeholder="Example: Orlando"
                value={form.location}
                onChange={handleFormChange}
                required
              />

              <label>Lead Source *</label>

              <select
                name="lead_source"
                value={form.lead_source}
                onChange={handleFormChange}
                required
              >
                <option value="WhatsApp">WhatsApp</option>
                <option value="Website">Website</option>
                <option value="Phone Call">Phone Call</option>
                <option value="Facebook">Facebook</option>
                <option value="Instagram">Instagram</option>
                <option value="Walk-in">Walk-in</option>
                <option value="Other">Other</option>
              </select>

              <button
                type="submit"
                disabled={saving}
              >
                {saving ? "Saving Customer..." : "Save Customer"}
              </button>

            </form>
          </section>
        )}

        {/* Error Message */}
        {status === "error" && (
          <section className="result-card error">
            <h2>Unable to identify caller</h2>
            <p>{errorMessage}</p>
          </section>
        )}

        {errorMessage && status !== "error" && (
          <section className="result-card error">
            <p>{errorMessage}</p>
          </section>
        )}

      </main>
    </div>
  );
}

export default App;
