PRAGMA foreign_keys=ON;
CREATE TABLE document(doc INTEGER PRIMARY KEY,title TEXT NOT NULL,structured INTEGER);
CREATE TABLE sentence(doc INTEGER REFERENCES document,ix INTEGER,body TEXT,PRIMARY KEY(doc,ix));
CREATE TABLE claim(id INTEGER PRIMARY KEY,split TEXT,body TEXT,state TEXT);
CREATE TABLE link(id INTEGER REFERENCES claim,doc INTEGER REFERENCES document,cited INTEGER,polarity TEXT,PRIMARY KEY(id,doc));
CREATE TABLE rationale(id INTEGER,doc INTEGER,alt INTEGER,PRIMARY KEY(id,doc,alt),FOREIGN KEY(id,doc) REFERENCES link);
CREATE TABLE membership(id INTEGER,doc INTEGER,alt INTEGER,ix INTEGER,PRIMARY KEY(id,doc,alt,ix),
 FOREIGN KEY(id,doc,alt) REFERENCES rationale,FOREIGN KEY(doc,ix) REFERENCES sentence);
CREATE TABLE design(id INTEGER PRIMARY KEY REFERENCES claim,block INTEGER,fold INTEGER,bridge INTEGER);
CREATE TABLE ranking(id INTEGER REFERENCES claim,method TEXT,rank INTEGER,doc INTEGER REFERENCES document,score REAL,PRIMARY KEY(id,method,rank));
CREATE TABLE prediction(id INTEGER PRIMARY KEY REFERENCES claim,decision TEXT,p_support REAL,p_contradict REAL,p_nei REAL,stage TEXT);
CREATE TABLE performance(domain TEXT,series TEXT,payload TEXT,PRIMARY KEY(domain,series));
