-- Sizing results now report grid limits, PV and optional money (contract 0.2.0): results
-- stored in the old shape can't be read, so they are cleared (run the study again).
UPDATE sizing_studies SET result = NULL;
