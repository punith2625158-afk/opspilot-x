-- Apply once after 003. Existing rows remain explicitly unsigned.
ALTER TABLE incident_audit ADD COLUMN integrity_tag CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NULL;
