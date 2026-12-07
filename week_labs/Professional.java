// 전문 개발자 24주 로컬 계약 실습. java week_labs/Professional.java 1
import java.net.URI;
import java.util.*;
import java.util.stream.*;

class Professional {
  static void check(boolean condition) { if (!condition) throw new AssertionError("계약 실패"); }
  static void w01() throws Exception {
    URI uri = URI.create("https://example.invalid/orders?id=1");
    check(uri.getScheme().equals("https") && uri.getPath().equals("/orders"));
    check(!uri.getHost().isBlank());
  }
  static void w02() {
    byte[] payload = "GET /health HTTP/1.1\r\n\r\n".getBytes(java.nio.charset.StandardCharsets.UTF_8);
    check(payload.length > 0 && new String(payload).startsWith("GET "));
    check(!new String(payload).startsWith("POST "));
  }
  static void w03() {
    long price = 4500L; int count = 2;
    check(Math.multiplyExact(price,count) == 9000L);
    try { Math.multiplyExact(Long.MAX_VALUE,2); throw new AssertionError(); }
    catch (ArithmeticException expected) { /* 오버플로를 묵살하지 않는다. */ }
  }
  static void w04() {
    check(parsePositive("2") == 2);
    try { parsePositive("0"); throw new AssertionError(); }
    catch (IllegalArgumentException expected) { }
  }
  static int parsePositive(String text) {
    int value = Integer.parseInt(text);
    if (value <= 0) throw new IllegalArgumentException("수량은 양수");
    return value;
  }
  record Order(String id, int quantity) {
    Order { if (quantity <= 0) throw new IllegalArgumentException("수량"); }
  }
  static void w05() {
    check(new Order("a",1).quantity() == 1);
    try { new Order("b",0); throw new AssertionError(); }
    catch (IllegalArgumentException expected) { }
  }
  static void w06() {
    List<Order> orders = List.of(new Order("a",1),new Order("b",2));
    int total = orders.stream().mapToInt(Order::quantity).sum();
    check(total == 3 && orders.size() == 2);
  }
  static void w07() {
    String sql = "SELECT total FROM orders WHERE store_id=?";
    check(sql.contains("?") && !sql.contains("store_id='A'"));
    // 실제 DB 연결과 매개변수 바인딩은 별도 SQL 실습에서 수행한다.
  }
  static void w08() {
    int stock = 1; int requested = 2;
    check(stock < requested); // 재고가 부족하면 쓰기를 시작하지 않는다.
    check(stock == 1);
  }
  static void w09() {
    String page = "<main><h1>주문</h1><label>수량<input type=number></label></main>";
    check(page.contains("<main>") && page.contains("<label>"));
  }
  static void w10() {
    String expression = "Promise.resolve(2).then(x => x * 2)";
    check(expression.contains(".then(") && expression.contains("=>"));
    // JavaScript 런타임에서 재실행하여 비동기 순서를 직접 관찰한다.
  }
  static void w11() {
    Map<String,Object> props = Map.of("orderId","a","status","paid");
    check(props.get("status").equals("paid") && !props.containsKey("mutableGlobal"));
  }
  static void w12() {
    String html = "<h1>" + escape("<주문>") + "</h1>";
    check(!html.contains("<주문>"));
    check(html.contains("&lt;주문&gt;"));
  }
  static String escape(String text) { return text.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;"); }
  static void w13() {
    String request = "/orders/1"; String controller = request.split("/")[1];
    String service = "find"; String repository = "orders";
    check(controller.equals("orders") && service.equals("find") && repository.equals("orders"));
  }
  static void w14() {
    Map<String,String> row = Map.of("id","7", "store_id","A");
    Order mapped = new Order(row.get("id"),1);
    check(mapped.id().equals("7"));
    check(row.containsKey("store_id"));
  }
  static void w15() {
    int success = createOrder(2), badInput = createOrder(0);
    check(success == 201 && badInput == 400);
  }
  static int createOrder(int qty) { return qty > 0 ? 201 : 400; }
  static void w16() {
    Map<String,String> user = Map.of("role","staff","store","A");
    check(allowed(user,"A") && !allowed(user,"B"));
  }
  static boolean allowed(Map<String,String> user,String store) { return user.get("store").equals(store); }
  static void w17() {
    String malicious = "<script>alert(1)</script>";
    check(!escape(malicious).contains("<script>"));
    check(escape(malicious).contains("&lt;script&gt;"));
  }
  static void w18() {
    Map<String,String> config = Map.of("port","8000","profile","local");
    check(Integer.parseInt(config.get("port")) > 0);
    check(!config.containsKey("secret")); // 자격 증명은 코드 설정에 넣지 않는다.
  }
  static void w19() {
    Map<String,String> cloud = Map.of("compute","EC2", "storage","S3", "database","RDS");
    check(cloud.size() == 3 && cloud.get("database").equals("RDS"));
    // 로컬 모델: IAM과 실제 배포는 계정 승인 후 실환경에서 시험한다.
  }
  static void w20() {
    Map<String,Boolean> pipeline = Map.of("test",false,"build",true,"review",true);
    check(!pipeline.values().stream().allMatch(Boolean::booleanValue));
  }
  static void w21() {
    Set<String> seen = new HashSet<>(); String eventId = "evt-1";
    check(seen.add(eventId) && !seen.add(eventId)); // 웹훅 재전송은 중복 처리
  }
  static void w22() {
    Map<String,String> docs = Map.of("a","환불은 영수증 지참", "b","배송은 2일");
    List<String> hits = docs.entrySet().stream().filter(x->x.getValue().contains("환불")).map(Map.Entry::getKey).toList();
    check(hits.equals(List.of("a")));
  }
  static void w23() {
    List<Integer> latency = List.of(120,130,140,900);
    check(Collections.max(latency)>500);
    check(latency.stream().mapToInt(Integer::intValue).sum()/latency.size()<500); // 평균이 긴 꼬리를 숨김
  }
  static void w24() {
    Map<String,Object> handoff = Map.of("build","java week_labs/Professional.java 24","rollback","v1","backup",true);
    check(handoff.size()==3 && handoff.get("backup").equals(true));
  }
  public static void main(String[] args) throws Exception {
    if (args.length != 1) throw new IllegalArgumentException("사용법: java week_labs/Professional.java 주차번호(1~24)");
    int week = Integer.parseInt(args[0]);
    switch(week) {
      case 1->w01();case 2->w02();case 3->w03();case 4->w04();case 5->w05();case 6->w06();
      case 7->w07();case 8->w08();case 9->w09();case 10->w10();case 11->w11();case 12->w12();
      case 13->w13();case 14->w14();case 15->w15();case 16->w16();case 17->w17();case 18->w18();
      case 19->w19();case 20->w20();case 21->w21();case 22->w22();case 23->w23();case 24->w24();
      default->throw new IllegalArgumentException("주차는 1~24");
    }
    System.out.printf("전문 개발자 WEEK %02d: 정상·실패 경계 확인 통과%n",week);
  }
}
