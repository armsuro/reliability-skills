package com.acme.billing;

import jakarta.persistence.*;
import java.time.LocalDate;

@Entity
public class Subscription {
  @Id Long id;
  @Version long version;
  String status;
  LocalDate renewsOn;
  long priceCents;
}
