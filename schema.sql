PRAGMA foreign_keys = ON;
CREATE TABLE users (
  user_id TEXT PRIMARY KEY,
  actor_role TEXT NOT NULL CHECK (actor_role IN ('candidate','recruiter','viewer'))
);
CREATE TABLE applications (
  application_id TEXT PRIMARY KEY CHECK (trim(application_id) <> ''),
  candidate_id TEXT NOT NULL REFERENCES users(user_id),
  status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','pending','open','closed')),
  submitted_date TEXT  -- ISO 8601 UTC, set on submit
);
CREATE TABLE transitions (
  from_status TEXT, to_status TEXT, actor_role TEXT, action TEXT,
  PRIMARY KEY (from_status, actor_role, action)
);
INSERT INTO transitions VALUES
 ('draft','pending','candidate','submit'),
 ('pending','open','recruiter','start_review'),
 ('pending','closed','candidate','withdraw'),
 ('pending','closed','recruiter','reject'),
 ('open','closed','candidate','withdraw'),
 ('open','closed','recruiter','close');
CREATE TABLE application_events (
  event_id INTEGER PRIMARY KEY,
  application_id TEXT NOT NULL REFERENCES applications(application_id),
  actor_id TEXT NOT NULL REFERENCES users(user_id),
  action TEXT NOT NULL,
  from_status TEXT NOT NULL,
  to_status TEXT NOT NULL,
  occurred_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);
CREATE TRIGGER new_is_draft BEFORE INSERT ON applications
WHEN NEW.status <> 'draft'
BEGIN SELECT RAISE(ABORT,'new application must be draft'); END;

CREATE TRIGGER check_event BEFORE INSERT ON application_events
BEGIN
  SELECT RAISE(ABORT,'stale or unknown application') WHERE NOT EXISTS
    (SELECT 1 FROM applications WHERE application_id=NEW.application_id AND status=NEW.from_status);
  SELECT RAISE(ABORT,'transition not permitted') WHERE NOT EXISTS
    (SELECT 1 FROM transitions t JOIN users u ON u.actor_role=t.actor_role
      WHERE u.user_id=NEW.actor_id AND t.action=NEW.action
        AND t.from_status=NEW.from_status AND t.to_status=NEW.to_status);
  SELECT RAISE(ABORT,'candidate does not own application') WHERE EXISTS
    (SELECT 1 FROM users u JOIN applications a ON a.application_id=NEW.application_id
      WHERE u.user_id=NEW.actor_id AND u.actor_role='candidate' AND a.candidate_id<>u.user_id);
END;
CREATE TRIGGER apply_event AFTER INSERT ON application_events
BEGIN
  UPDATE applications SET status=NEW.to_status,
    submitted_date=CASE WHEN NEW.action='submit' THEN NEW.occurred_at ELSE submitted_date END
  WHERE application_id=NEW.application_id;
END;
CREATE TRIGGER no_direct_status BEFORE UPDATE OF status ON applications
WHEN NOT EXISTS (SELECT 1 FROM application_events e
  WHERE e.event_id=(SELECT max(event_id) FROM application_events WHERE application_id=OLD.application_id)
    AND e.from_status=OLD.status AND e.to_status=NEW.status)
BEGIN SELECT RAISE(ABORT,'change status through application_events'); END;
CREATE TRIGGER events_no_update BEFORE UPDATE ON application_events
BEGIN SELECT RAISE(ABORT,'events are append-only'); END;
CREATE TRIGGER events_no_delete BEFORE DELETE ON application_events
BEGIN SELECT RAISE(ABORT,'events are append-only'); END;
