-- ========================
-- ADMIN
-- ========================
CREATE OR REPLACE FUNCTION sp_login_admin(p_username TEXT, p_password TEXT)
RETURNS TABLE(nom TEXT)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT nom
    FROM admin
    WHERE nom = p_username AND mot_de_passe = p_password;
END;
$$;

-- ========================
-- SERVICES (Emplacements)
-- ========================
CREATE OR REPLACE FUNCTION sp_list_services()
RETURNS TABLE(numero INT, nom TEXT, description TEXT, longitude FLOAT, latitude FLOAT)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT numero, nom, description, longitude, latitude
    FROM emplacement
    ORDER BY numero ASC;
END;
$$;

CREATE OR REPLACE PROCEDURE sp_add_service(p_nom TEXT, p_description TEXT, p_longitude FLOAT, p_latitude FLOAT)
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO emplacement(nom, description, longitude, latitude)
    VALUES(p_nom, p_description, p_longitude, p_latitude);
END;
$$;

CREATE OR REPLACE PROCEDURE sp_update_service(p_numero INT, p_nom TEXT, p_description TEXT, p_longitude FLOAT, p_latitude FLOAT)
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE emplacement
    SET nom = p_nom,
        description = p_description,
        longitude = p_longitude,
        latitude = p_latitude
    WHERE numero = p_numero;
END;
$$;

CREATE OR REPLACE PROCEDURE sp_delete_service(p_numero INT)
LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM emplacement WHERE numero = p_numero;
END;
$$;

-- ========================
-- ACCESS POINTS
-- ========================
CREATE OR REPLACE FUNCTION sp_list_access_points()
RETURNS TABLE(mac_address TEXT, nom TEXT, ssid TEXT, frequence FLOAT, description TEXT, longitude FLOAT, latitude FLOAT)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT mac_address, nom, ssid, frequence, description, longitude, latitude
    FROM access_points
    ORDER BY mac_address ASC;
END;
$$;

CREATE OR REPLACE PROCEDURE sp_add_access_point(p_mac TEXT, p_nom TEXT, p_ssid TEXT, p_freq FLOAT, p_desc TEXT, p_long FLOAT, p_lat FLOAT)
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO access_points(mac_address, nom, ssid, frequence, description, longitude, latitude)
    VALUES(p_mac, p_nom, p_ssid, p_freq, p_desc, p_long, p_lat);
END;
$$;

CREATE OR REPLACE PROCEDURE sp_update_access_point(p_old_mac TEXT, p_new_mac TEXT, p_nom TEXT, p_ssid TEXT, p_freq FLOAT, p_desc TEXT, p_long FLOAT, p_lat FLOAT)
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE access_points
    SET mac_address = p_new_mac,
        nom = p_nom,
        ssid = p_ssid,
        frequence = p_freq,
        description = p_desc,
        longitude = p_long,
        latitude = p_lat
    WHERE mac_address = p_old_mac;
END;
$$;

CREATE OR REPLACE PROCEDURE sp_delete_access_point(p_mac TEXT)
LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM access_points WHERE mac_address = p_mac;
END;
$$;