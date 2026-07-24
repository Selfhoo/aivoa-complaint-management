import { createAsyncThunk, createSlice, nanoid } from "@reduxjs/toolkit";
import api, { apiErrorMessage } from "../api/client.js";

const FIELD_KEYS = [
  "complaint_source",
  "customer_name",
  "product_name",
  "product_strength_grade",
  "batch_lot_number",
  "manufacturing_date",
  "expiry_date",
  "quantity_affected",
  "quantity_unit",
  "complaint_type",
  "complaint_date",
  "description",
  "initial_severity",
  "priority",
];

const emptyFormData = () => Object.fromEntries(FIELD_KEYS.map((k) => [k, ""]));

const initialState = {
  rawText: "",
  uploadedFileName: null,
  extractionStatus: "idle", // idle | loading | succeeded | failed
  extractionProgress: 0,
  formData: emptyFormData(),
  aiFilledFields: [],
  completeness: null, // { score, gaps, clarifying_questions, gated }
  error: null,

  chatThreadId: nanoid(),
  chatMessages: [],
  chatStatus: "idle",

  saveStatus: "idle",
  saveError: null,
  lastSavedComplaint: null,
};

function applyExtractionResult(state, result) {
  const filled = [];
  for (const key of FIELD_KEYS) {
    const value = result.extracted?.[key];
    if (value !== null && value !== undefined && value !== "") {
      state.formData[key] = value;
      filled.push(key);
    }
  }
  state.aiFilledFields = filled;
  state.completeness = {
    score: result.completeness_score,
    gaps: result.completeness_gaps || [],
    clarifying_questions: result.clarifying_questions || [],
    gated: result.gated,
    risk_justification: result.risk_justification || null,
  };
}

// Ticks the progress bar up towards ~90% while the request is in flight;
// the reducer snaps it to 100 on fulfillment. Backend returns one response
// (not a stream), so this is a UX approximation of the reference UI's
// progress bar, not a real per-chunk progress signal.
function startProgressTicker(dispatch) {
  const interval = setInterval(() => {
    dispatch(intakeSlice.actions.tickProgress());
  }, 350);
  return () => clearInterval(interval);
}

export const extractFromText = createAsyncThunk(
  "intake/extractFromText",
  async (rawText, { dispatch, rejectWithValue }) => {
    const stop = startProgressTicker(dispatch);
    try {
      const { data } = await api.post("/complaints/extract", { raw_text: rawText });
      return data;
    } catch (error) {
      return rejectWithValue(apiErrorMessage(error));
    } finally {
      stop();
    }
  }
);

export const extractFromFile = createAsyncThunk(
  "intake/extractFromFile",
  async (file, { dispatch, rejectWithValue }) => {
    const stop = startProgressTicker(dispatch);
    try {
      const form = new FormData();
      form.append("file", file);
      const { data } = await api.post("/complaints/parse-file", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return data;
    } catch (error) {
      return rejectWithValue(apiErrorMessage(error));
    } finally {
      stop();
    }
  }
);

export const sendChatMessage = createAsyncThunk(
  "intake/sendChatMessage",
  async (message, { getState, rejectWithValue }) => {
    const state = getState().intake;
    try {
      const { data } = await api.post("/chat", {
        message,
        thread_id: state.chatThreadId,
        draft_context: state.formData,
      });
      return data;
    } catch (error) {
      return rejectWithValue(apiErrorMessage(error));
    }
  }
);

export const saveComplaint = createAsyncThunk(
  "intake/saveComplaint",
  async (_, { getState, rejectWithValue }) => {
    const state = getState().intake;
    const payload = { ...state.formData };
    // Backend expects these to be omitted, not empty strings, when unset.
    for (const key of Object.keys(payload)) {
      if (payload[key] === "") delete payload[key];
    }
    payload.raw_source_text = state.rawText || null;
    payload.completeness_score = state.completeness?.score ?? null;
    payload.completeness_gaps = state.completeness?.gaps ?? null;
    payload.clarifying_questions = state.completeness?.clarifying_questions ?? null;
    payload.risk_justification = state.completeness?.risk_justification ?? null;
    try {
      const { data } = await api.post("/complaints", payload);
      return data;
    } catch (error) {
      return rejectWithValue(apiErrorMessage(error));
    }
  }
);

const intakeSlice = createSlice({
  name: "intake",
  initialState,
  reducers: {
    setRawText(state, action) {
      state.rawText = action.payload;
    },
    setUploadedFileName(state, action) {
      state.uploadedFileName = action.payload;
    },
    updateField(state, action) {
      const { field, value } = action.payload;
      state.formData[field] = value;
      // A manual edit means it's no longer purely "AI-filled".
      state.aiFilledFields = state.aiFilledFields.filter((f) => f !== field);
    },
    tickProgress(state) {
      if (state.extractionProgress < 90) {
        state.extractionProgress += Math.random() * 12 + 4;
      }
    },
    resetForm(state) {
      state.rawText = "";
      state.uploadedFileName = null;
      state.extractionStatus = "idle";
      state.extractionProgress = 0;
      state.formData = emptyFormData();
      state.aiFilledFields = [];
      state.completeness = null;
      state.error = null;
      state.saveStatus = "idle";
      state.saveError = null;
      state.lastSavedComplaint = null;
      state.chatThreadId = nanoid();
      state.chatMessages = [];
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(extractFromText.pending, (state) => {
        state.extractionStatus = "loading";
        state.extractionProgress = 10;
        state.error = null;
      })
      .addCase(extractFromText.fulfilled, (state, action) => {
        state.extractionStatus = "succeeded";
        state.extractionProgress = 100;
        applyExtractionResult(state, action.payload);
      })
      .addCase(extractFromText.rejected, (state, action) => {
        state.extractionStatus = "failed";
        state.extractionProgress = 0;
        state.error = action.payload;
      })
      .addCase(extractFromFile.pending, (state) => {
        state.extractionStatus = "loading";
        state.extractionProgress = 10;
        state.error = null;
      })
      .addCase(extractFromFile.fulfilled, (state, action) => {
        state.extractionStatus = "succeeded";
        state.extractionProgress = 100;
        state.rawText = action.payload.raw_text || state.rawText;
        applyExtractionResult(state, action.payload);
      })
      .addCase(extractFromFile.rejected, (state, action) => {
        state.extractionStatus = "failed";
        state.extractionProgress = 0;
        state.error = action.payload;
      })
      .addCase(sendChatMessage.pending, (state, action) => {
        state.chatStatus = "loading";
        state.chatMessages.push({
          id: nanoid(),
          role: "user",
          content: action.meta.arg,
        });
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.chatStatus = "idle";
        state.chatMessages.push({
          id: nanoid(),
          role: "assistant",
          content: action.payload.reply,
        });
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.chatStatus = "idle";
        state.chatMessages.push({
          id: nanoid(),
          role: "assistant",
          content: `Sorry, I couldn't respond: ${action.payload}`,
          isError: true,
        });
      })
      .addCase(saveComplaint.pending, (state) => {
        state.saveStatus = "loading";
        state.saveError = null;
      })
      .addCase(saveComplaint.fulfilled, (state, action) => {
        state.saveStatus = "succeeded";
        state.lastSavedComplaint = action.payload;
      })
      .addCase(saveComplaint.rejected, (state, action) => {
        state.saveStatus = "failed";
        state.saveError = action.payload;
      });
  },
});

export const { setRawText, setUploadedFileName, updateField, resetForm } = intakeSlice.actions;
export { FIELD_KEYS };
export default intakeSlice.reducer;
