package com.acme.billing;

import java.time.LocalDate;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface SubscriptionRepository extends JpaRepository<Subscription, Long> {
  List<Subscription> findTop500ByStatusAndRenewsOnLessThanEqual(String status, LocalDate day);
}
