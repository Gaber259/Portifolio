-- Optional six-table experiment, preserving the original report table.
CREATE TABLE vendor(part_no TEXT PRIMARY KEY NOT NULL, vendor TEXT NOT NULL, country TEXT NOT NULL);
INSERT INTO vendor
SELECT part_no, 'vendor-' || (row_number() OVER (ORDER BY part_no) % 12),
       CASE row_number() OVER (ORDER BY part_no) % 3 WHEN 0 THEN 'DE' WHEN 1 THEN 'CN' ELSE 'US' END
FROM part;
CREATE TABLE site_dim(site TEXT PRIMARY KEY NOT NULL, region TEXT NOT NULL, manager TEXT NOT NULL);
INSERT INTO site_dim
SELECT site, 'region-' || row_number() OVER (ORDER BY site), 'mgr-' || row_number() OVER (ORDER BY site)
FROM (SELECT DISTINCT site FROM machine);
CREATE TABLE report_jobpart_wide AS
SELECT j.job_id, m.machine_id, m.site, sd.region, j.technician, jp.part_no,
       p.part_price, v.vendor, j.done_on
FROM job j
JOIN machine m ON m.machine_id = j.machine_id
JOIN site_dim sd ON sd.site = m.site
JOIN job_part jp ON jp.job_id = j.job_id
JOIN part p ON p.part_no = jp.part_no
JOIN vendor v ON v.part_no = p.part_no;
