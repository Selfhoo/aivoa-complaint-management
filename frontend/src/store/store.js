import { configureStore } from "@reduxjs/toolkit";
import intakeReducer from "./intakeSlice.js";
import complaintsReducer from "./complaintsSlice.js";

export const store = configureStore({
  reducer: {
    intake: intakeReducer,
    complaints: complaintsReducer,
  },
});
