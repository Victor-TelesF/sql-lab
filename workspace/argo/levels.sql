-- Níveis medidos dos perfis catalogados em argo.profiles (uma linha por nível com algum valor presente).
CREATE TABLE argo.levels (
    netcdf_file text NOT NULL,
    profile_index integer NOT NULL,
    level_index integer NOT NULL CHECK (level_index >= 0),
    pres real, pres_qc text,
    pres_adjusted real, pres_adjusted_qc text, pres_adjusted_error real,
    temp real, temp_qc text,
    temp_adjusted real, temp_adjusted_qc text, temp_adjusted_error real,
    psal real, psal_qc text,
    psal_adjusted real, psal_adjusted_qc text, psal_adjusted_error real,
    PRIMARY KEY (netcdf_file, profile_index, level_index),
    FOREIGN KEY (netcdf_file, profile_index) REFERENCES argo.profiles (netcdf_file, profile_index),
    CHECK (num_nonnulls(pres, pres_adjusted, pres_adjusted_error, temp, temp_adjusted, temp_adjusted_error,
                        psal, psal_adjusted, psal_adjusted_error) > 0),
    CHECK ((pres_qc IS NULL OR pres_qc ~ '^[0-9]$') AND (temp_qc IS NULL OR temp_qc ~ '^[0-9]$') AND (psal_qc IS NULL OR psal_qc ~ '^[0-9]$')
       AND (pres_adjusted_qc IS NULL OR pres_adjusted_qc ~ '^[0-9]$') AND (temp_adjusted_qc IS NULL OR temp_adjusted_qc ~ '^[0-9]$')
       AND (psal_adjusted_qc IS NULL OR psal_adjusted_qc ~ '^[0-9]$'))
);
