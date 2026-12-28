package main

import (
	"context"
	"database/sql"
	"encoding/json"
	"log"
	"net/http"
	"os"
	"time"
)

type service struct {
	db    *sql.DB
	rates *http.Client
}

type transferRequest struct {
	ID     string `json:"id"`
	From   int64  `json:"from"`
	To     int64  `json:"to"`
	Amount int64  `json:"amount"`
}

func (s *service) transfer(w http.ResponseWriter, r *http.Request) {
	var req transferRequest
	if err := json.NewDecoder(http.MaxBytesReader(w, r.Body, 1<<16)).Decode(&req); err != nil || req.Amount <= 0 {
		http.Error(w, "bad request", http.StatusBadRequest)
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), 5*time.Second)
	defer cancel()

	// transfers.id is the primary key, so a repeated request is rejected here.
	res, err := s.db.ExecContext(ctx,
		`INSERT INTO transfers (id, from_id, to_id, amount) VALUES ($1, $2, $3, $4) ON CONFLICT DO NOTHING`,
		req.ID, req.From, req.To, req.Amount)
	if err != nil {
		http.Error(w, "unavailable", http.StatusServiceUnavailable)
		return
	}
	if n, _ := res.RowsAffected(); n == 0 {
		w.WriteHeader(http.StatusOK)
		return
	}

	res, err = s.db.ExecContext(ctx,
		`UPDATE accounts SET balance = balance - $1 WHERE id = $2 AND balance >= $1`, req.Amount, req.From)
	if err != nil {
		http.Error(w, "unavailable", http.StatusServiceUnavailable)
		return
	}
	if n, _ := res.RowsAffected(); n == 0 {
		http.Error(w, "insufficient funds", http.StatusConflict)
		return
	}
	if _, err = s.db.ExecContext(ctx,
		`UPDATE accounts SET balance = balance + $1 WHERE id = $2`, req.Amount, req.To); err != nil {
		http.Error(w, "unavailable", http.StatusServiceUnavailable)
		return
	}
	w.WriteHeader(http.StatusCreated)
}

func (s *service) statements(w http.ResponseWriter, r *http.Request) {
	ctx, cancel := context.WithTimeout(r.Context(), 20*time.Second)
	defer cancel()
	rows, err := s.db.QueryContext(ctx, `SELECT id FROM accounts`)
	if err != nil {
		http.Error(w, "unavailable", http.StatusServiceUnavailable)
		return
	}
	defer rows.Close()

	for rows.Next() {
		var id int64
		if err := rows.Scan(&id); err != nil {
			http.Error(w, "unavailable", http.StatusServiceUnavailable)
			return
		}
		go s.sendStatement(id)
	}
	w.WriteHeader(http.StatusAccepted)
}

func (s *service) sendStatement(id int64) {
	resp, err := s.rates.Post(os.Getenv("MAIL_URL"), "application/json", nil)
	if err != nil {
		log.Printf("statement for account %d failed: %v", id, err)
		return
	}
	defer resp.Body.Close()
}
