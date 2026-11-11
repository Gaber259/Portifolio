-- Each example runs on its own fresh five-row fixture in verify.py.

-- name: update_anomaly
UPDATE flat5 SET site = 'Bielefeld' WHERE job_id = 1 AND part_no = 'P-0001';

-- name: insert_anomaly
INSERT INTO flat5(job_id, machine_id, site, technician, part_no, part_price)
VALUES (NULL, NULL, NULL, NULL, 'P-0099', 12.00);

-- name: delete_anomaly
DELETE FROM flat5 WHERE job_id = 1;
