import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    record Order(int id, String store, String requestId, int quantity, int unitPrice, int total) {}

    static class StoreService {
        private final List<Order> orders = new ArrayList<>();
        private final Map<String, Integer> inventory = new HashMap<>();

        StoreService() {
            inventory.put("하단", 2);
            inventory.put("만덕", 1);
        }

        synchronized Order place(String store, String requestId, int quantity, int price) {
            if (quantity < 1 || quantity > 50 || price < 0) {
                throw new IllegalArgumentException("수량과 가격을 확인해 주세요.");
            }
            if (store == null || store.isBlank() || requestId == null || requestId.isBlank()) {
                throw new IllegalArgumentException("매장과 요청 ID를 확인해 주세요.");
            }
            int total = Math.multiplyExact(quantity, price);
            for (Order order : orders) {
                if (order.store().equals(store) && order.requestId().equals(requestId)) {
                    if (order.quantity() != quantity || order.unitPrice() != price) {
                        throw new IllegalArgumentException("같은 요청 ID의 주문 내용이 다릅니다.");
                    }
                    return order;
                }
            }
            int remaining = inventory.getOrDefault(store, 0);
            if (remaining < quantity) throw new IllegalStateException("재고 부족");
            inventory.put(store, remaining - quantity);
            Order order = new Order(orders.size() + 1, store, requestId, quantity, price, total);
            orders.add(order);
            return order;
        }

        List<Order> listFor(String store) {
            return orders.stream().filter(order -> order.store().equals(store)).toList();
        }

        int remaining(String store) {
            return inventory.getOrDefault(store, 0);
        }
    }

    public static void main(String[] args) {
        StoreService service = new StoreService();
        Order first = service.place("하단", "request-001", 1, 3000);
        Order retry = service.place("하단", "request-001", 1, 3000);
        if (first != retry || service.listFor("하단").size() != 1) throw new AssertionError("중복 주문");
        if (service.remaining("하단") != 1) throw new AssertionError("재고 오류");
        if (!service.listFor("만덕").isEmpty()) throw new AssertionError("매장 분리 오류");
        try {
            service.place("하단", "request-001", 2, 3000);
            throw new AssertionError("변경된 중복 요청이 허용됨");
        } catch (IllegalArgumentException expected) {
            // An idempotency key cannot be reused with a different payload.
        }
        service.place("만덕", "request-001", 1, 3000);
        if (service.listFor("만덕").size() != 1) throw new AssertionError("매장별 요청 ID 분리 오류");
        System.out.println("통과 · 중복 요청, 변경된 재요청 거부, 재고, 매장별 조회");
    }
}
