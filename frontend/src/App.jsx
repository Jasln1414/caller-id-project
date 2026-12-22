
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
  const [callSummary, setCallSummary] = useState(null);
  const [callHistory, setCallHistory] = useState([]);
  const [employeeSummary, setEmployeeSummary] = useState([]);
  const [simulatedCall, setSimulatedCall] = useState({
    phoneNumber: "",
    callType: "incoming",
    employeeName: "",
    durationSeconds: "",
    notes: ""
  });
  const [simulating, setSimulating] = useState(false);
  const [incomingCallPopup, setIncomingCallPopup] = useState(null);

  // Latest WhatsApp event
  const [whatsappEvent, setWhatsappEvent] = useState(null);

  const [form, setForm] = useState({
    name: "",
    email: "",
    location: "",
    lead_source: "Webinar Pipeline",
    father_name: "",
    mother_name: ""
  });

  const pipelines = [
    "Webinar Pipeline",
    "Seminar Pipeline",
    "Meta Ads Pipeline",
    "College Admissions Pipeline"
  ];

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

  // Show incoming Twilio calls while the dashboard is open.
  useEffect(() => {
    let isMounted = true;
    let lastCallSid = null;

    const fetchTwilioCall = async () => {
      try {
        const response = await axios.get(`${API_URL}/latest-twilio-call`);
        const call = response.data.event;

        if (!isMounted || !call || !call.call_sid || call.call_sid === lastCallSid) {
          return;
        }

        lastCallSid = call.call_sid;
        setPhoneNumber(call.phone_number || "");
        setCustomer(call.customer || null);
        setStatus(call.status || "new_customer");
        setCallSummary(call.call_summary || null);
        setCallHistory(call.call_history || []);
        setEmployeeSummary(call.employee_summary || []);
        setErrorMessage("");
        setIncomingCallPopup({
          source: "twilio",
          status: call.status || "new_customer",
          customer: call.customer || null,
          phone_number: call.phone_number || "Unknown caller",
        });

        if (call.status === "new_customer") {
          setForm({
            name: "",
            email: "",
            location: "",
            lead_source: "Webinar Pipeline",
            father_name: "",
            mother_name: "",
          });
        }
      } catch (error) {
        console.error("Twilio call polling error:", error);
      }
    };

    fetchTwilioCall();
    const interval = setInterval(fetchTwilioCall, 2000);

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
    setCallSummary(null);
    setCallHistory([]);
    setEmployeeSummary([]);

    try {
      const response = await axios.post(
        `${API_URL}/incoming-call`,
        {
          phone_number: phoneNumber.trim()
        }
      );

      setStatus(response.data.status);
      setCustomer(response.data.customer || null);
      setCallSummary(response.data.call_summary || null);
      setCallHistory(response.data.call_history || []);
      setEmployeeSummary(response.data.employee_summary || []);

      if (response.data.status === "new_customer") {
        setForm({
          name: "",
          email: "",
          location: "",
          lead_source: "Webinar Pipeline",
          father_name: "",
          mother_name: ""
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
          lead_source: form.lead_source,
          father_name: form.father_name.trim() || null,
          mother_name: form.mother_name.trim() || null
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
    setCallSummary(null);
    setCallHistory([]);
    setEmployeeSummary([]);

    setErrorMessage("");

    if (whatsappEvent.status === "new_customer") {
      setForm({
        name: "",
        email: "",
        location: "",
        lead_source: "Webinar Pipeline",
        father_name: "",
        mother_name: ""
      });
    }

    window.scrollTo({
      top: 0,
      behavior: "smooth"
    });
  };

  const handleSimulatedCallChange = (event) => {
    const { name, value } = event.target;
    setSimulatedCall((previous) => ({
      ...previous,
      [name]: value
    }));
  };

  const simulateIncomingCall = async (event) => {
    event.preventDefault();

    if (!simulatedCall.phoneNumber.trim()) {
      alert("Please enter a phone number.");
      return;
    }

    setSimulating(true);
    setErrorMessage("");
    setPhoneNumber(simulatedCall.phoneNumber.trim());

    try {
      const identifyResponse = await axios.post(
        `${API_URL}/incoming-call`,
        { phone_number: simulatedCall.phoneNumber.trim() }
      );

      setStatus(identifyResponse.data.status);
      setCustomer(identifyResponse.data.customer || null);
      setCallSummary(identifyResponse.data.call_summary || null);
      setCallHistory(identifyResponse.data.call_history || []);
      setEmployeeSummary(identifyResponse.data.employee_summary || []);

      if (identifyResponse.data.status === "new_customer") {
        setForm({
          name: "",
          email: "",
          location: "",
          lead_source: "Webinar Pipeline",
          father_name: "",
          mother_name: ""
        });
      }

      if (simulatedCall.employeeName.trim()) {
        await axios.post(`${API_URL}/record-call`, {
          phone_number: simulatedCall.phoneNumber.trim(),
          call_type: simulatedCall.callType,
          employee_name: simulatedCall.employeeName.trim(),
          duration_seconds: Number(simulatedCall.durationSeconds) || 0,
          notes: simulatedCall.notes.trim() || null
        });

        const refreshedResponse = await axios.post(
          `${API_URL}/incoming-call`,
          { phone_number: simulatedCall.phoneNumber.trim() }
        );
        setStatus(refreshedResponse.data.status);
        setCustomer(refreshedResponse.data.customer || null);
        setCallSummary(refreshedResponse.data.call_summary || null);
        setCallHistory(refreshedResponse.data.call_history || []);
        setEmployeeSummary(refreshedResponse.data.employee_summary || []);

        setIncomingCallPopup({
          status: refreshedResponse.data.status,
          customer: refreshedResponse.data.customer || null
        });
      } else {
        setIncomingCallPopup({
          status: identifyResponse.data.status,
          customer: identifyResponse.data.customer || null
        });
      }

      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (error) {
      setStatus("error");
      setErrorMessage(
        error.response?.data?.detail ||
        "Unable to simulate the incoming call."
      );
    } finally {
      setSimulating(false);
    }
  };

  return (
    <div className="dashboard">
      {incomingCallPopup && (
        <div className="incoming-call-overlay" role="dialog" aria-modal="true">
          <div className="incoming-call-popup">
            <button
              className="popup-close"
              type="button"
              aria-label="Close incoming call popup"
              onClick={() => setIncomingCallPopup(null)}
            >
              ×
            </button>
            {incomingCallPopup.status === "existing_customer" ? (
              <>
                <h2>
                  {incomingCallPopup.source === "twilio"
                    ? "Live Incoming Call"
                    : "Incoming Call"}
                </h2>
                <p><strong>{incomingCallPopup.customer.name}</strong></p>
                <p>{incomingCallPopup.customer.phone_number}</p>
                <p>{incomingCallPopup.customer.location || "Location not available"}</p>
              </>
            ) : (
              <>
                <h2>
                  {incomingCallPopup.source === "twilio"
                    ? "Live Call — New Customer"
                    : "New Customer"}
                </h2>
                <p>{incomingCallPopup.phone_number || simulatedCall.phoneNumber}</p>
              </>
            )}
          </div>
        </div>
      )}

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

        {/* Simulated Incoming Call */}
        <section className="search-card">
          <h2>Simulate Incoming Call</h2>

          <form className="registration-form" onSubmit={simulateIncomingCall}>
            <label>Caller Phone Number *</label>
            <input
              type="tel"
              name="phoneNumber"
              placeholder="+14075550101"
              value={simulatedCall.phoneNumber}
              onChange={handleSimulatedCallChange}
              required
            />

            <label>Call Type</label>
            <select
              name="callType"
              value={simulatedCall.callType}
              onChange={handleSimulatedCallChange}
            >
              <option value="incoming">Incoming</option>
              <option value="outgoing">Outgoing</option>
            </select>

            <label>Employee Name</label>
            <input
              type="text"
              name="employeeName"
              placeholder="Employee name"
              value={simulatedCall.employeeName}
              onChange={handleSimulatedCallChange}
            />

            <label>Duration (seconds)</label>
            <input
              type="number"
              name="durationSeconds"
              min="0"
              value={simulatedCall.durationSeconds}
              onChange={handleSimulatedCallChange}
            />

            <label>Call Notes</label>
            <input
              type="text"
              name="notes"
              placeholder="Previous conversation notes"
              value={simulatedCall.notes}
              onChange={handleSimulatedCallChange}
            />

            <button type="submit" disabled={simulating}>
              {simulating ? "Processing Call..." : "Simulate Call and Identify"}
            </button>
          </form>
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

            <p>
              <strong>Father's Name:</strong>{" "}
              {customer.father_name || "Not available"}
            </p>

            <p>
              <strong>Mother's Name:</strong>{" "}
              {customer.mother_name || "Not available"}
            </p>

            {callSummary && (
              <div className="call-summary">
                <h3>Call Summary</h3>
                <p>
                  <strong>Incoming:</strong>{" "}
                  {callSummary.total_incoming_calls}
                </p>
                <p>
                  <strong>Outgoing:</strong>{" "}
                  {callSummary.total_outgoing_calls}
                </p>
              </div>
            )}

            {employeeSummary.length > 0 && (
              <div>
                <h3>Employee Summary</h3>
                {employeeSummary.map((employee) => (
                  <p key={employee.employee_name}>
                    <strong>{employee.employee_name}:</strong>{" "}
                    {employee.incoming_calls} incoming,{" "}
                    {employee.outgoing_calls} outgoing
                  </p>
                ))}
              </div>
            )}

            {callHistory.length > 0 && (
              <div>
                <h3>Call History</h3>
                {callHistory.map((call) => (
                  <div className="history-item" key={call.call_id}>
                    <p>
                      <strong>{call.call_type}</strong>
                      {call.employee_name
                        ? ` - ${call.employee_name}`
                        : ""}
                    </p>
                    <p>
                      {call.call_time
                        ? new Date(call.call_time).toLocaleString()
                        : "Unknown date"}{" "}
                      - {call.duration_seconds} seconds
                    </p>
                    {call.notes && <p>Notes: {call.notes}</p>}
                  </div>
                ))}
              </div>
            )}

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

              <label>Father's Name</label>
              <input
                type="text"
                name="father_name"
                placeholder="Enter father's name"
                value={form.father_name}
                onChange={handleFormChange}
              />

              <label>Mother's Name</label>
              <input
                type="text"
                name="mother_name"
                placeholder="Enter mother's name"
                value={form.mother_name}
                onChange={handleFormChange}
              />

              <label>Lead Source *</label>

              <select
                name="lead_source"
                value={form.lead_source}
                onChange={handleFormChange}
                required
              >
                {pipelines.map((pipeline) => (
                  <option key={pipeline} value={pipeline}>
                    {pipeline}
                  </option>
                ))}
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
