package com.acme.billing;

import java.time.LocalDate;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestTemplate;

@Service
public class SubscriptionService {
  private final SubscriptionRepository repo;
  private final KafkaTemplate<String, String> kafka;
  private final RestTemplate http = new RestTemplate();

  public SubscriptionService(SubscriptionRepository repo, KafkaTemplate<String, String> kafka) {
    this.repo = repo;
    this.kafka = kafka;
  }

  @Transactional
  public void cancel(long id) {
    Subscription s = repo.findById(id).orElseThrow();
    s.status = "CANCELLED";
    repo.save(s);
    kafka.send("subscription-cancelled", String.valueOf(id));
  }

  @Scheduled(cron = "0 0 3 * * *")
  public void renewAll() {
    for (Subscription s : repo.findTop500ByStatusAndRenewsOnLessThanEqual("ACTIVE", LocalDate.now())) {
      renew(s);
    }
  }

  @Transactional
  public void renew(Subscription s) {
    http.postForEntity(System.getenv("PAYMENTS_URL") + "/charges",
        new Charge(s.id, s.priceCents), Void.class);
    s.renewsOn = s.renewsOn.plusMonths(1);
    repo.save(s);
  }

  record Charge(long subscriptionId, long cents) {}
}
