import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import api, { apiErrorMessage } from "../api/client.js";

const initialState = {
  items: [],
  listStatus: "idle",
  listError: null,

  selected: null,
  selectedStatus: "idle",
  selectedError: null,

  analyzeStatus: "idle",
  analyzeError: null,
};

export const fetchComplaints = createAsyncThunk(
  "complaints/fetchComplaints",
  async (filters = {}, { rejectWithValue }) => {
    try {
      const { data } = await api.get("/complaints", { params: filters });
      return data;
    } catch (error) {
      return rejectWithValue(apiErrorMessage(error));
    }
  }
);

export const fetchComplaintById = createAsyncThunk(
  "complaints/fetchComplaintById",
  async (id, { rejectWithValue }) => {
    try {
      const { data } = await api.get(`/complaints/${id}`);
      return data;
    } catch (error) {
      return rejectWithValue(apiErrorMessage(error));
    }
  }
);

export const runAnalysis = createAsyncThunk(
  "complaints/runAnalysis",
  async (id, { rejectWithValue }) => {
    try {
      const { data } = await api.post(`/complaints/${id}/analyze`);
      return { id, ...data };
    } catch (error) {
      return rejectWithValue(apiErrorMessage(error));
    }
  }
);

export const updateComplaint = createAsyncThunk(
  "complaints/updateComplaint",
  async ({ id, changes }, { rejectWithValue }) => {
    try {
      const { data } = await api.put(`/complaints/${id}`, changes);
      return data;
    } catch (error) {
      return rejectWithValue(apiErrorMessage(error));
    }
  }
);

const complaintsSlice = createSlice({
  name: "complaints",
  initialState,
  reducers: {
    clearSelected(state) {
      state.selected = null;
      state.selectedStatus = "idle";
      state.selectedError = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchComplaints.pending, (state) => {
        state.listStatus = "loading";
        state.listError = null;
      })
      .addCase(fetchComplaints.fulfilled, (state, action) => {
        state.listStatus = "succeeded";
        state.items = action.payload.items;
      })
      .addCase(fetchComplaints.rejected, (state, action) => {
        state.listStatus = "failed";
        state.listError = action.payload;
      })
      .addCase(fetchComplaintById.pending, (state) => {
        state.selectedStatus = "loading";
        state.selectedError = null;
      })
      .addCase(fetchComplaintById.fulfilled, (state, action) => {
        state.selectedStatus = "succeeded";
        state.selected = action.payload;
      })
      .addCase(fetchComplaintById.rejected, (state, action) => {
        state.selectedStatus = "failed";
        state.selectedError = action.payload;
      })
      .addCase(runAnalysis.pending, (state) => {
        state.analyzeStatus = "loading";
        state.analyzeError = null;
      })
      .addCase(runAnalysis.fulfilled, (state, action) => {
        state.analyzeStatus = "succeeded";
        if (state.selected && state.selected.id === action.payload.id) {
          state.selected = {
            ...state.selected,
            duplicate_matches: action.payload.duplicate_matches,
            root_cause_suggestions: action.payload.root_cause_suggestions,
            capa_recommendations: action.payload.capa_recommendations,
            ai_summary: action.payload.ai_summary,
            status: "Under Investigation",
          };
        }
      })
      .addCase(runAnalysis.rejected, (state, action) => {
        state.analyzeStatus = "failed";
        state.analyzeError = action.payload;
      })
      .addCase(updateComplaint.fulfilled, (state, action) => {
        state.selected = action.payload;
      });
  },
});

export const { clearSelected } = complaintsSlice.actions;
export default complaintsSlice.reducer;
